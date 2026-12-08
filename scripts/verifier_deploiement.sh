#!/usr/bin/env bash
# Vérifications après un déploiement, depuis n'importe quelle machine (curl) et, sur le serveur, côté Django.
#
# Usage: scripts/verifier_deploiement.sh https://votre-domaine [--sans-django]
# Sort avec le code 1 si une vérification échoue.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/_commun.sh"

URL="${1:-}"; [ -n "$URL" ] || { sed -n '2,6p' "$0" | sed 's/^# \{0,1\}//'; exit 2; }
URL="${URL%/}"; DJANGO=1; [ "${2:-}" = "--sans-django" ] && DJANGO=0
ECHECS=0
verifier() {
    # $1: libellé, $2: code HTTP attendu (motif grep -E), $3: chemin, $4: options curl facultatives
    local code
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 ${4:-} "$URL$3" || echo 000)"
    if echo "$code" | grep -Eq "^($2)$"; then ok "$1 ($code)"; else echo "${ROUGE}ECHEC${RAZ}  $1: code $code, attendu $2" >&2; ECHECS=$((ECHECS+1)); fi
}

etape "Pages publiques"
verifier "Accueil (après redirection éventuelle)" "200" "/" "-L"
verifier "Connexion" "200" "/login/"
verifier "Contact" "200" "/web/contact/"
verifier "Politique de confidentialité" "200" "/web/politique-de-confidentialite/"
verifier "Page inconnue renvoie 404" "404" "/cette-page-n-existe-pas/"

etape "HTTPS et en-têtes"
if [ "${URL#https://}" != "$URL" ]; then
    ENTETES="$(curl -sI --max-time 20 "$URL/" || true)"
    echo "$ENTETES" | grep -qi "^strict-transport-security" && ok "HSTS présent" || { echo "${ROUGE}ECHEC${RAZ}  HSTS absent" >&2; ECHECS=$((ECHECS+1)); }
    echo "$ENTETES" | grep -qi "includesubdomains\|preload" && { echo "${ROUGE}ECHEC${RAZ}  HSTS avec includeSubDomains/preload: interdit (docs/deploy/attentions.md)" >&2; ECHECS=$((ECHECS+1)); } || ok "HSTS sans sous-domaines ni preload"
    HTTP="http://${URL#https://}"
    CODE="$(curl -s -o /dev/null -w '%{http_code}' --max-time 20 "$HTTP/" || echo 000)"
    echo "$CODE" | grep -Eq "^(301|302|308)$" && ok "HTTP redirige vers HTTPS ($CODE)" || { echo "${ROUGE}ECHEC${RAZ}  HTTP ne redirige pas ($CODE)" >&2; ECHECS=$((ECHECS+1)); }
else
    alerte "URL sans https: contrôles HTTPS ignorés (production = HTTPS obligatoire)."
fi

etape "Fichiers"
verifier "Fichier privé refusé sans connexion" "302|401|403|404" "/fichiers/adhesion/cv/x.pdf"
verifier "media/ ne liste rien" "403|404" "/media/"
verifier "Dossier privé non exposé" "403|404" "/media/adhesion/cv/"
verifier "Fichiers statiques servis" "200" "/static/admin/css/base.css"

etape "Espaces protégés"
verifier "Back-office exige une connexion" "302|403" "/backoffice/dashboard/"
verifier "Paramètres exigent une connexion" "302|403" "/backoffice/parametres/"

if [ "$DJANGO" = 1 ] && [ -f manage.py ]; then
    trouver_python
    etape "Côté Django (serveur)"
    manage check --deploy 2>&1 | tail -n 8
    manage rapport_base || ECHECS=$((ECHECS+1))
    echo "Rappel: tester à la main une inscription (e-mail reçu, lien vers le bon domaine) et « Mot de passe oublié »."
fi

echo
if [ "$ECHECS" -eq 0 ]; then ok "Toutes les vérifications automatiques passent."; else echo "${ROUGE}$ECHECS vérification(s) en échec.${RAZ}" >&2; exit 1; fi
