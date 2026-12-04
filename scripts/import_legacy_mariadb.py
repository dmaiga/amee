"""Import compatible rows from the local MariaDB dump into migrated PostgreSQL.

Run only against a disposable, empty development database. The dump contains
real personal data. Nothing from it is printed or committed by this script.
"""

import argparse
import os
import re
import sys
from pathlib import Path

import django
import psycopg
from psycopg import sql
from psycopg.types.json import Jsonb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "amee.settings")
django.setup()

from django.apps import apps  # noqa: E402
from django.conf import settings  # noqa: E402
from django.db import models  # noqa: E402


def split_values(value_text):
    rows, row, value = [], [], []
    quoted = escaped = inside = False
    for char in value_text:
        if escaped:
            value.append({"0": "\0", "n": "\n", "r": "\r", "t": "\t"}.get(char, char))
            escaped = False
        elif quoted and char == "\\":
            escaped = True
        elif char == "'":
            quoted = not quoted
        elif not quoted and char == "(":
            inside = True
            row, value = [], []
        elif not quoted and char in ",)" and inside:
            raw = "".join(value).strip()
            row.append(None if raw == "NULL" else raw)
            value = []
            if char == ")":
                rows.append(row)
                inside = False
        elif inside:
            value.append(char)
    return rows


def read_dump(path):
    content = path.read_text(encoding="utf-8")
    tables = {}
    for match in re.finditer(r"CREATE TABLE `([^`]+)` \((.*?)\) ENGINE=", content, re.S):
        name, definition = match.groups()
        tables[name] = {"columns": re.findall(r"^  `([^`]+)` ", definition, re.M), "rows": []}
    for match in re.finditer(r"INSERT INTO `([^`]+)` VALUES\s*(.*?);", content, re.S):
        name, values = match.groups()
        tables[name]["rows"].extend(split_values(values))
    return tables


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dump", type=Path)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    source = read_dump(args.dump)
    model_by_table = {model._meta.db_table: model for model in apps.get_models()}
    excluded = {"django_migrations", "django_content_type", "auth_permission", "django_admin_log", "django_session"}
    connection = psycopg.connect(**{
        "dbname": settings.DATABASES["default"]["NAME"],
        "user": settings.DATABASES["default"]["USER"],
        "password": settings.DATABASES["default"]["PASSWORD"],
        "host": settings.DATABASES["default"]["HOST"],
        "port": settings.DATABASES["default"]["PORT"],
    })
    with connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            targets = {row[0] for row in cursor.fetchall()}
            for name, data in source.items():
                if not data["rows"] or name in excluded or name not in targets:
                    continue
                if name not in model_by_table:
                    print(f"SKIP {name}: no Django model")
                    continue
                model = model_by_table[name]
                fields = {field.column: field for field in model._meta.concrete_fields}
                columns = [col for col in data["columns"] if col in fields]
                missing = [field.column for field in fields.values()
                           if field.column not in columns and not field.auto_created]
                print(f"{name}: {len(data['rows'])} rows; {len(columns)} compatible columns; missing required: {missing}")
            if not args.apply:
                return
            cursor.execute("SELECT COUNT(*) FROM accounts_user")
            if cursor.fetchone()[0]:
                raise RuntimeError("Target database already has users; import requires an empty database")
            cursor.execute("SET CONSTRAINTS ALL DEFERRED")
            for name, data in source.items():
                if not data["rows"] or name in excluded or name not in targets or name not in model_by_table:
                    continue
                model = model_by_table[name]
                fields = {field.column: field for field in model._meta.concrete_fields}
                indices = [i for i, col in enumerate(data["columns"]) if col in fields]
                columns = [data["columns"][i] for i in indices]
                additions = []
                for field in fields.values():
                    if field.column in columns or field.auto_created:
                        continue
                    if field.has_default():
                        value = field.get_default()
                    elif field.null:
                        value = None
                    elif field.blank and isinstance(field, (models.CharField, models.TextField)):
                        value = ""
                    else:
                        raise RuntimeError(f"Missing required {name}.{field.column}")
                    columns.append(field.column)
                    additions.append(Jsonb(value) if isinstance(field, models.JSONField) and value is not None else value)
                statement = sql.SQL("INSERT INTO {} ({}) VALUES ({})").format(
                    sql.Identifier(name), sql.SQL(", ").join(map(sql.Identifier, columns)),
                    sql.SQL(", ").join(sql.Placeholder() for _ in columns),
                )
                for row in data["rows"]:
                    values = []
                    for i in indices:
                        col = data["columns"][i]
                        value = row[i]
                        if value is not None and isinstance(fields[col], models.BooleanField):
                            value = value == "1"
                        if value is not None and isinstance(fields[col], models.JSONField):
                            value = Jsonb(value)
                        values.append(value)
                    cursor.execute(statement, values + additions)
                if "id" in columns:
                    cursor.execute("SELECT pg_get_serial_sequence(%s, 'id')", (name,))
                    sequence = cursor.fetchone()[0]
                    if sequence:
                        cursor.execute(sql.SQL("SELECT setval(%s, COALESCE((SELECT MAX(id) FROM {}), 1))").format(sql.Identifier(name)), (sequence,))
            # The data migration ran before these legacy rows were imported.
            # Mark already validated transactions as applied to avoid replaying
            # their membership and accounting effects on a later save.
            cursor.execute("UPDATE tresorerie_transaction SET appliquee_le = cree_le WHERE statut = 'VALIDEE' AND appliquee_le IS NULL")
            print("Import complete")


if __name__ == "__main__":
    main()
