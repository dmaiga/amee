#!/usr/bin/env bash
# Sauvegarde la base PostgreSQL, PRIVATE_MEDIA_ROOT et media/ : les trois contiennent
# des données personnelles ou des contenus publiés, voir docs/deploy.md section 9.
#
# Usage: scripts/sauvegarder.sh
# Variables lues depuis .env (DB_*) et, en plus, optionnelles dans .env ou l'environnement:
#   BACKUP_DIR               dossier de sortie (défaut: <projet>/backups)
#   BACKUP_RETENTION_JOURS   purge des sauvegardes plus anciennes (défaut: 30, 0 désactive la purge)
#   BACKUP_GPG_PASSPHRASE    si définie, chaque fichier produit est chiffré (gpg --symmetric)
#                            et la version en clair est supprimée. Sans elle: AUCUN chiffrement,
#                            à ne pas laisser ainsi en production (données personnelles en clair).
set -euo pipefail

PROJET_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJET_DIR"

if [ ! -f .env ]; then
    echo "Erreur: .env introuvable à la racine du projet ($PROJET_DIR)." >&2
    exit 1
fi

# .env contient des valeurs non sourçables telles quelles en bash (ex: un email avec "<...>"
# dans DEFAULT_FROM_EMAIL). On extrait seulement les variables nécessaires, une à une.
lire_env() {
    # $1: nom de variable; valeur vide si absente ou commentée (ne doit jamais faire
    # échouer le script sous `set -e`: une variable optionnelle absente est normale).
    grep -E "^$1=" .env | tail -n 1 | cut -d= -f2- || true
}

DB_NAME="$(lire_env DB_NAME)"
DB_USER="$(lire_env DB_USER)"
DB_PASSWORD="$(lire_env DB_PASSWORD)"
DB_HOST="$(lire_env DB_HOST)"
DB_PORT="$(lire_env DB_PORT)"
PRIVATE_MEDIA_ROOT="$(lire_env PRIVATE_MEDIA_ROOT)"
BACKUP_DIR="${BACKUP_DIR:-$(lire_env BACKUP_DIR)}"
BACKUP_RETENTION_JOURS="${BACKUP_RETENTION_JOURS:-$(lire_env BACKUP_RETENTION_JOURS)}"
BACKUP_GPG_PASSPHRASE="${BACKUP_GPG_PASSPHRASE:-$(lire_env BACKUP_GPG_PASSPHRASE)}"

if [ -z "$DB_NAME" ] || [ -z "$DB_USER" ]; then
    echo "Erreur: DB_NAME/DB_USER introuvables dans .env." >&2
    exit 1
fi

DOSSIER="${BACKUP_DIR:-$PROJET_DIR/backups}"
RETENTION_JOURS="${BACKUP_RETENTION_JOURS:-30}"
[ -z "$RETENTION_JOURS" ] && RETENTION_JOURS=30
HORODATAGE="$(date +%Y%m%d_%H%M%S)"
mkdir -p "$DOSSIER"
chmod 700 "$DOSSIER"

chiffrer() {
    # $1: chemin du fichier en clair, supprimé une fois chiffré si BACKUP_GPG_PASSPHRASE est définie.
    if [ -n "${BACKUP_GPG_PASSPHRASE:-}" ]; then
        gpg --batch --yes --passphrase "$BACKUP_GPG_PASSPHRASE" --symmetric --cipher-algo AES256 -o "$1.gpg" "$1"
        rm -f "$1"
        echo "  -> $1.gpg"
    else
        echo "  -> $1 (NON CHIFFRÉ: définir BACKUP_GPG_PASSPHRASE)"
    fi
}

echo "Base de données PostgreSQL ($DB_NAME)..."
DUMP="$DOSSIER/db_${HORODATAGE}.sql"
PGPASSWORD="$DB_PASSWORD" pg_dump -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5432}" -U "$DB_USER" --no-owner --no-privileges "$DB_NAME" > "$DUMP"
chiffrer "$DUMP"

if [ -n "${PRIVATE_MEDIA_ROOT:-}" ] && [ -d "$PRIVATE_MEDIA_ROOT" ]; then
    echo "Fichiers privés (PRIVATE_MEDIA_ROOT)..."
    ARCHIVE_PRIVE="$DOSSIER/private_media_${HORODATAGE}.tar.gz"
    tar -czf "$ARCHIVE_PRIVE" -C "$(dirname "$PRIVATE_MEDIA_ROOT")" "$(basename "$PRIVATE_MEDIA_ROOT")"
    chiffrer "$ARCHIVE_PRIVE"
else
    echo "PRIVATE_MEDIA_ROOT absent ou introuvable, ignoré." >&2
fi

if [ -d "$PROJET_DIR/media" ]; then
    echo "Fichiers publics (media/)..."
    ARCHIVE_MEDIA="$DOSSIER/media_${HORODATAGE}.tar.gz"
    tar -czf "$ARCHIVE_MEDIA" -C "$PROJET_DIR" media
    chiffrer "$ARCHIVE_MEDIA"
else
    echo "media/ introuvable, ignoré." >&2
fi

if [ "$RETENTION_JOURS" -gt 0 ] 2>/dev/null; then
    echo "Purge des sauvegardes de plus de ${RETENTION_JOURS} jours dans $DOSSIER..."
    find "$DOSSIER" -maxdepth 1 -type f -mtime "+${RETENTION_JOURS}" -print -delete
fi

echo "Sauvegarde terminée: $DOSSIER"
