#!/usr/bin/env bash
# Installe les tâches planifiées : le contenu de docs/deploy/crontab.serveur.txt devient le crontab.
# Usage (depuis le dossier du projet) :  scripts/installer_cron.sh
# Une copie de l'ancien crontab est gardée dans ~/amee_backups/ (retour arrière : crontab <copie>).
set -e
cd "$(dirname "$0")/.."
mkdir -p ~/amee_backups
COPIE=~/amee_backups/crontab_avant_$(date +%Y%m%d_%H%M%S).txt
crontab -l > "$COPIE" 2>/dev/null || true
# Adresse qui reçoit les erreurs de cron : variable CRON_MAILTO du .env (vide = aucun e-mail).
DESTINATAIRE="$(grep -E '^CRON_MAILTO=' .env 2>/dev/null | head -n1 | cut -d= -f2- | tr -d '"' | tr -d "'" || true)"
TEMP="$(mktemp)"
sed "s|^MAILTO=.*|MAILTO=\"${DESTINATAIRE}\"|" docs/deploy/crontab.serveur.txt > "$TEMP"
crontab "$TEMP"
rm -f "$TEMP"
echo "Ancien crontab gardé dans : $COPIE"
echo "Crontab installé, tâches actives :"
crontab -l | grep -vE '^\s*(#|$)'
