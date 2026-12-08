#!/usr/bin/env bash
# Première mise en service: reprend l'ancienne base MariaDB (dump SQL) et les médias dans la base PostgreSQL neuve.
#
# Usage:
#   scripts/migrer_depuis_mariadb.sh DUMP.sql MEDIAS.tar.gz [--yes] [--sans-media]
#
# Prérequis: base PostgreSQL VIDE créée et renseignée dans .env (DB_*), environnement virtuel installé
# (pip install -r requirements.txt). Le dump vient de `mysqldump` (voir docs/deploy/checklist.md, étape 2)
# et l'archive de `tar czf` du dossier media/ de l'ancien site.
#
# Ce que fait le script, dans l'ordre (il s'arrête à la première erreur):
#   1 contrôles   2 migrate   3 import en simulation puis réel   4 reprise des données importées
#   5 médias (extraction, fichiers privés)   6 identifiants membres   7 miniatures   8 collectstatic
#   9 check --deploy   10 rapport de contrôle.
# Il ne supprime jamais rien et refuse de tourner sur une base qui contient déjà des comptes.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_commun.sh"

DUMP="${1:-}"; MEDIAS="${2:-}"; SANS_MEDIA=0
[ -n "$DUMP" ] && [ -n "$MEDIAS" ] || { sed -n '2,16p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
shift 2
for argument in "$@"; do
    case "$argument" in
        --yes) OUI_A_TOUT=1 ;;
        --sans-media) SANS_MEDIA=1 ;;
        *) echec "Option inconnue: $argument" ;;
    esac
done

trouver_python
etape "1. Contrôles préalables"
verifier_env_production
[ -f "$DUMP" ] || echec "Dump introuvable: $DUMP"
if [ "$SANS_MEDIA" = 0 ]; then
    [ -f "$MEDIAS" ] || echec "Archive des médias introuvable: $MEDIAS"
    # Lecture complète du listing (jamais `head`/`grep -q` sur le tube: sous pipefail, tar tué par SIGPIPE fait échouer le test).
    LISTE="$(tar tzf "$MEDIAS" 2>&1)" || echec "Archive illisible ou corrompue: $MEDIAS (comparer sha256sum avec celui de l'ancien serveur)."
    NB_MEDIA="$(printf '%s\n' "$LISTE" | grep -Ec '^(\./)?media(/|$)' || true)"
    if [ "$NB_MEDIA" -eq 0 ]; then
        echo "Premières entrées de l'archive:" >&2; printf '%s\n' "$LISTE" | sed -n '1,5p' >&2
        echec "L'archive doit contenir un dossier racine « media/ » (refaire: cd <ancien site> && tar czf amee_media.tar.gz media)."
    fi
    ok "archive des médias lisible ($NB_MEDIA entrées sous media/)"
fi
grep -q "INSERT INTO \`accounts_user\`" "$DUMP" || echec "Ce dump ne contient pas accounts_user: est-ce bien la base AMEE ?"
if grep -qE "^INSERT INTO \`[a-z_]+\` \(" "$DUMP"; then
    echec "Dump avec INSERT à colonnes nommées (--complete-insert): refaire le dump sans cette option."
fi
manage check >/dev/null && ok "configuration Django valide"
ERREUR_BASE="$(mktemp)"
if manage shell -c "from django.db import connection; connection.ensure_connection()" >/dev/null 2>"$ERREUR_BASE"; then
    ok "connexion à PostgreSQL réussie (base $(lire_env DB_NAME), utilisateur $(lire_env DB_USER))"
else
    echo "Dernière ligne de l'erreur: $(grep -E 'OperationalError|FATAL' "$ERREUR_BASE" | tail -n 1 | cut -c1-300)" >&2
    echec "Connexion à PostgreSQL impossible. Sur cPanel (PostgreSQL Databases): 1) copier le nom EXACT de la base et de l'utilisateur tels qu'affichés (le préfixe du compte est ajouté une seule fois), 2) « Add User To Database » avec ALL PRIVILEGES (sans cela: « no pg_hba.conf entry »), 3) vérifier DB_NAME, DB_USER, DB_PASSWORD, DB_HOST dans .env."
fi
rm -f "$ERREUR_BASE"

etape "2. Création du schéma (migrate)"
manage migrate --noinput
EXISTANTS="$(manage shell -c "from accounts.models import User; print(User.objects.count())" | tail -n 1)"
[ "$EXISTANTS" = "0" ] || echec "La base contient déjà $EXISTANTS compte(s): l'import exige une base vide (il n'est lancé qu'une fois)."

etape "3. Import des données (simulation)"
"$PYTHON" scripts/import_legacy_mariadb.py "$DUMP"
echo
echo "Lire ci-dessus: « missing required » liste des colonnes nouvelles remplies par défaut (normal)."
echo "Une ligne « SKIP … no Django model » ou une erreur est à examiner AVANT de continuer."
confirmer "Lancer l'import réel ?"
etape "3 bis. Import réel"
"$PYTHON" scripts/import_legacy_mariadb.py "$DUMP" --apply

etape "4. Reprise des données importées (confirmation des comptes, rôles, périodes, transactions, identifiants)"
manage reprise_donnees_importees
confirmer "Appliquer cette reprise ?"
manage reprise_donnees_importees --appliquer

if [ "$SANS_MEDIA" = 0 ]; then
    etape "5. Médias"
    if [ -d media ] && [ -n "$(ls -A media 2>/dev/null)" ]; then
        alerte "media/ n'est pas vide: l'archive sera extraite par-dessus (les fichiers de même nom sont écrasés)."
        confirmer "Extraire quand même ?"
    fi
    tar xzf "$MEDIAS" -C "$PROJET_DIR"
    ok "médias extraits dans $PROJET_DIR/media"
    proteger_fichiers_prives
    echo "Fichiers privés à déplacer hors de media/ (simulation):"
    manage fichiers_prives --dry-run
    alerte "La recompression des images est irréversible: l'archive d'origine ($MEDIAS) est votre copie de secours, ne pas la supprimer."
    confirmer "Déplacer les fichiers privés et recompresser les images ?"
    manage fichiers_prives
fi

etape "6. Identifiants des membres (MEM-AAAA-NNN)"
manage corriger_ids_membres --dry-run
manage corriger_ids_membres
echo "Si le rapport final signale un mandat ou des comptes du Bureau manquants: seed_mandat, seed_board_roles,"
echo "seed_members_be --password (voir docs/deploy/checklist.md) puis seed_board_membership."

etape "7. Miniatures"
manage regenerer_miniatures
manage generer_miniatures_avatars

proteger_fichiers_prives

etape "8. Fichiers statiques"
manage collectstatic --noinput

etape "9. Contrôle de déploiement"
manage check --deploy || alerte "check --deploy signale des points: seuls security.W005 et security.W021 sont tolérés."

etape "10. Rapport de contrôle"
manage rapport_base
echo
ok "Migration terminée. Suite: créer le SUPERADMIN si besoin (createsuperuser), installer les crons, redémarrer l'application, lancer scripts/verifier_deploiement.sh."
