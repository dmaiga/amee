#!/usr/bin/env bash
# Mise à jour standard du code en production, toujours dans le même ordre.
#
# Usage: scripts/deployer.sh [--yes] [--sans-pull]
#   --yes         ne demande aucune confirmation
#   --sans-pull   n'exécute pas `git pull` (code déjà déposé autrement)
# Variables optionnelles (.env ou environnement):
#   REDEMARRAGE   commande qui relance l'application (ex. "touch tmp/restart.txt" pour Passenger).
#                 Sans elle, le script indique de redémarrer à la main.
#
# Étapes: contrôles -> sauvegarde -> code -> dépendances -> migrations -> statiques -> check --deploy
#         -> redémarrage -> rapport. S'arrête à la première erreur; la sauvegarde permet de revenir en arrière.
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_commun.sh"

PULL=1
for argument in "$@"; do
    case "$argument" in
        --yes) OUI_A_TOUT=1 ;;
        --sans-pull) PULL=0 ;;
        *) echec "Option inconnue: $argument" ;;
    esac
done

trouver_python
etape "1. Contrôles"
verifier_env_production
if [ "$PULL" = 1 ]; then
    [ -z "$(git status --porcelain --untracked-files=no)" ] || echec "Des fichiers suivis ont été modifiés sur le serveur: les valider ou les annuler avant de déployer."
fi

etape "2. Sauvegarde (base + fichiers)"
if [ -x scripts/sauvegarder.sh ]; then scripts/sauvegarder.sh; else echec "scripts/sauvegarder.sh introuvable ou non exécutable."; fi

etape "3. Code"
AVANT="$(git rev-parse --short HEAD 2>/dev/null || echo inconnu)"
if [ "$PULL" = 1 ]; then git pull --ff-only; fi
APRES="$(git rev-parse --short HEAD 2>/dev/null || echo inconnu)"
echo "Version: $AVANT -> $APRES"

etape "4. Dépendances"
"$PYTHON" -m pip install -r requirements.txt --quiet
ok "requirements.txt installé"

etape "5. Migrations"
if ! manage makemigrations --check --dry-run >/dev/null; then
    echec "Des migrations manquent dans le code (makemigrations --check): les créer et les valider en développement, jamais ici."
fi
manage migrate --plan | tail -n 25
confirmer "Appliquer ces migrations ?"
manage migrate --noinput

proteger_fichiers_prives

etape "6. Fichiers statiques"
manage collectstatic --noinput

etape "7. Contrôle de déploiement"
manage check --deploy || alerte "check --deploy signale des points: seuls security.W005 et security.W021 sont tolérés."

etape "8. Redémarrage"
COMMANDE="${REDEMARRAGE:-$(lire_env REDEMARRAGE)}"
if [ -n "$COMMANDE" ]; then
    bash -c "$COMMANDE" && ok "application relancée ($COMMANDE)"
else
    alerte "REDEMARRAGE non défini: redémarrer l'application à la main (ex. touch tmp/restart.txt)."
fi

etape "9. Rapport"
manage rapport_base
echo
ok "Déploiement terminé ($AVANT -> $APRES). Suite: scripts/verifier_deploiement.sh https://votre-domaine"
