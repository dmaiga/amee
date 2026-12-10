#!/usr/bin/env bash
# Installe les tâches planifiées : le contenu de docs/deploy/crontab.serveur.txt devient le crontab.
# Usage (depuis le dossier du projet) :  scripts/installer_cron.sh
# Une copie de l'ancien crontab est gardée dans ~/amee_backups/ (retour arrière : crontab <copie>).
set -e
cd "$(dirname "$0")/.."
mkdir -p ~/amee_backups
COPIE=~/amee_backups/crontab_avant_$(date +%Y%m%d_%H%M%S).txt
crontab -l > "$COPIE" 2>/dev/null || true
crontab docs/deploy/crontab.serveur.txt
echo "Ancien crontab gardé dans : $COPIE"
echo "Crontab installé, tâches actives :"
crontab -l | grep -vE '^\s*(#|$)'
