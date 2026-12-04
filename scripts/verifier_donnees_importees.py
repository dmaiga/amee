"""Empreinte des données locales importées, sans exporter de valeurs personnelles.

La référence conserve les colonnes présentes avant de nouvelles migrations. Une
vérification ultérieure compare ces mêmes colonnes, même si le schéma a grandi.
Ne jamais committer le manifeste : il décrit la structure de la base locale.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amee.settings")

import django  # noqa: E402

django.setup()

import psycopg  # noqa: E402
from psycopg import sql  # noqa: E402
from django.conf import settings  # noqa: E402


def connexion():
    db = settings.DATABASES["default"]
    return psycopg.connect(
        dbname=db["NAME"], user=db["USER"], password=db["PASSWORD"],
        host=db["HOST"], port=db["PORT"],
    )


def empreinte(cursor, table, colonnes):
    requete = sql.SQL("SELECT {} FROM {} ORDER BY id").format(
        sql.SQL(", ").join(map(sql.Identifier, colonnes)), sql.Identifier(table)
    )
    cursor.execute(requete)
    digest = hashlib.sha256()
    nombre = 0
    for ligne in cursor:
        valeurs = json.dumps(ligne, default=str, ensure_ascii=False, separators=(",", ":"))
        digest.update(valeurs.encode("utf-8"))
        digest.update(b"\n")
        nombre += 1
    return {"count": nombre, "sha256": digest.hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["baseline", "check"])
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()

    with connexion() as db, db.cursor() as cursor:
        if args.mode == "baseline":
            cursor.execute("""SELECT tablename FROM pg_tables
                           WHERE schemaname = 'public' AND tablename NOT LIKE 'django_%'
                           AND tablename NOT LIKE 'auth_%' ORDER BY tablename""")
            tables = [row[0] for row in cursor]
            resultat = {}
            for table in tables:
                cursor.execute("""SELECT column_name FROM information_schema.columns
                               WHERE table_schema = 'public' AND table_name = %s
                               ORDER BY ordinal_position""", (table,))
                colonnes = [row[0] for row in cursor]
                if "id" not in colonnes:
                    continue
                info = empreinte(cursor, table, colonnes)
                if info["count"]:
                    resultat[table] = {"columns": colonnes, **info}
            args.manifest.write_text(json.dumps(resultat, indent=2, ensure_ascii=False), encoding="utf-8")
            print(f"Référence créée : {len(resultat)} tables non vides")
            return

        reference = json.loads(args.manifest.read_text(encoding="utf-8"))
        divergences = []
        for table, attendu in reference.items():
            obtenu = empreinte(cursor, table, attendu["columns"])
            if obtenu["count"] != attendu["count"] or obtenu["sha256"] != attendu["sha256"]:
                divergences.append(table)
        print(f"Tables vérifiées : {len(reference)} ; divergences : {len(divergences)}")
        if divergences:
            print("Tables concernées : " + ", ".join(divergences))
            raise SystemExit(1)


if __name__ == "__main__":
    main()
