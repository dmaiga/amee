#!/usr/bin/env bash
# Installe les tâches planifiées depuis docs/deploy/crontab.serveur.txt (aucun copier-coller).
#
# Usage: scripts/installer_cron.sh [--yes] [FICHIER]
#
# - sauvegarde d'abord le crontab actuel dans <BACKUP_DIR ou ~/amee_backups>/crontab_avant_<date>.txt ;
# - contrôle le fichier (chemins existants, commandes complètes) avant d'installer ;
# - REMPLACE tout le crontab de l'utilisateur par le contenu du fichier (le crontab actuel est affiché avant).
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_commun.sh"

FICHIER="docs/deploy/crontab.serveur.txt"
for argument in "$@"; do
    case "$argument" in
        --yes) OUI_A_TOUT=1 ;;
        -*) echec "Option inconnue: $argument" ;;
        *) FICHIER="$argument" ;;
    esac
done
[ -f "$FICHIER" ] || echec "Fichier introuvable: $FICHIER"
command -v crontab >/dev/null || echec "La commande crontab n'existe pas sur cette machine."

etape "1. Contrôle du fichier $FICHIER"
# Commandes collées sans espace (ex. « manage.pypurger_inscriptions »): erreur typique d'un copier-coller.
if grep -nE 'manage\.py[a-z_]' "$FICHIER" | grep -v '^[0-9]*:#'; then echec "Commande collée sans espace après manage.py."; fi
PYTHONS="$(grep -v '^#' "$FICHIER" | grep -oE '/[^ ]+/bin/python' | sort -u || true)"
for py in $PYTHONS; do [ -x "$py" ] || echec "Interpréteur introuvable: $py (adapter le fichier au serveur)."; done
PROJETS="$(grep -v '^#' "$FICHIER" | grep -oE 'cd [^ ]+' | sort -u | cut -d' ' -f2 || true)"
for dossier in $PROJETS; do [ -f "$dossier/manage.py" ] || echec "Projet introuvable: $dossier (pas de manage.py)."; done
LIGNES="$(grep -cvE '^\s*(#|$)' "$FICHIER" || true)"
ok "fichier valide ($LIGNES lignes actives)"
mkdir -p "$PROJET_DIR/logs" && ok "dossier des journaux: $PROJET_DIR/logs"

etape "2. Crontab actuel"
DOSSIER="${BACKUP_DIR:-$(lire_env BACKUP_DIR)}"; DOSSIER="${DOSSIER:-$HOME/amee_backups}"
mkdir -p "$DOSSIER" && chmod 700 "$DOSSIER"
COPIE="$DOSSIER/crontab_avant_$(date +%Y%m%d_%H%M%S).txt"
if crontab -l > "$COPIE" 2>/dev/null; then
    cat "$COPIE"; ok "copie de l'ancien crontab: $COPIE"
else
    : > "$COPIE"; echo "(aucun crontab existant)"
fi

etape "3. Installation"
confirmer "Remplacer le crontab par le contenu de $FICHIER ?"
crontab "$FICHIER"
ok "crontab installé. Contenu actif:"
crontab -l | grep -vE '^\s*(#|$)'
echo
echo "Vérifier dans une minute: ls -l $PROJET_DIR/logs/ (cron-courrier.log doit exister et rester vide)."
echo "Retour arrière: crontab $COPIE"
