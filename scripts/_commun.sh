# Fonctions communes aux scripts de déploiement (à "sourcer", jamais à lancer seul).
# Convention: chaque script se place à la racine du projet, lit .env avec `lire_env` (jamais `source .env`,
# certaines valeurs ne sont pas sourçables en bash) et lance Django avec l'interpréteur de l'environnement
# virtuel (variable PYTHON pour en imposer un autre).

PROJET_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJET_DIR"

if [ -t 1 ]; then ROUGE=$'\033[31m'; VERT=$'\033[32m'; JAUNE=$'\033[33m'; GRAS=$'\033[1m'; RAZ=$'\033[0m'; else ROUGE=; VERT=; JAUNE=; GRAS=; RAZ=; fi

etape()  { echo; echo "${GRAS}== $*${RAZ}"; }
ok()     { echo "${VERT}OK${RAZ}  $*"; }
alerte() { echo "${JAUNE}ATTENTION${RAZ}  $*" >&2; }
echec()  { echo "${ROUGE}ERREUR${RAZ}  $*" >&2; exit 1; }

lire_env() {
    # $1: nom de variable. Valeur vide si absente (ne fait jamais échouer le script sous `set -e`).
    # Une variable déjà présente dans l'environnement l'emporte sur .env (comme django-environ).
    if [ -n "${!1:-}" ]; then printf '%s\n' "${!1}"; return 0; fi
    [ -f .env ] || return 0
    grep -E "^$1=" .env | tail -n 1 | cut -d= -f2- | sed -e 's/^"//' -e 's/"$//' || true
}

trouver_python() {
    # Ordre : PYTHON explicite, environnement virtuel actif, .venv/venv du projet, environnement cPanel
    # (~/virtualenv/<chemin du projet>/<version>/bin/python), puis python3 du système.
    if [ -n "${PYTHON:-}" ]; then return; fi
    if [ -n "${VIRTUAL_ENV:-}" ] && [ -x "$VIRTUAL_ENV/bin/python" ]; then PYTHON="$VIRTUAL_ENV/bin/python"; return; fi
    for candidat in .venv/bin/python venv/bin/python; do
        if [ -x "$candidat" ]; then PYTHON="$candidat"; return; fi
    done
    local projet cpanel
    projet="$(pwd)"
    cpanel="$(ls -d "$HOME"/virtualenv/"${projet#"$HOME"/}"/*/bin/python 2>/dev/null | sort -V | tail -n1 || true)"
    if [ -n "$cpanel" ] && [ -x "$cpanel" ]; then PYTHON="$cpanel"; return; fi
    PYTHON="$(command -v python3 || true)"
    [ -n "$PYTHON" ] || echec "Python introuvable (définir PYTHON=/chemin/vers/python)."
}

manage() { "$PYTHON" manage.py "$@"; }

confirmer() {
    # $1: question. Réponse attendue: "oui". Avec --yes (OUI_A_TOUT=1), répond oui sans demander.
    if [ "${OUI_A_TOUT:-0}" = "1" ]; then return 0; fi
    read -r -p "$1 Tapez « oui » pour continuer : " reponse
    [ "$reponse" = "oui" ] || echec "Abandon à votre demande."
}

verifier_env_production() {
    [ -f .env ] || echec ".env introuvable à la racine ($PROJET_DIR). Copier .env.example et le renseigner."
    [ "$(lire_env DEBUG)" = "False" ] || alerte "DEBUG n'est pas à False dans .env : normal en local, interdit en production."
    for variable in SECRET_KEY ALLOWED_HOSTS DB_NAME DB_USER DB_PASSWORD SITE_URL; do
        [ -n "$(lire_env "$variable")" ] || echec "$variable absent de .env."
    done
    [ "$(lire_env SECRET_KEY)" != "change-me" ] || echec "SECRET_KEY est encore « change-me »."
    case "$(lire_env SITE_URL)" in https://*|http://*) ;; *) echec "SITE_URL doit commencer par https:// (deux barres), valeur actuelle: $(lire_env SITE_URL)";; esac
    [ "$(lire_env DEBUG)" != "False" ] || case "$(lire_env SITE_URL)" in https://*) ;; *) alerte "SITE_URL n'est pas en https:// alors que DEBUG=False." ;; esac
    for origine in $(lire_env CSRF_TRUSTED_ORIGINS | tr ',' ' '); do
        case "$origine" in https://*|http://*) ;; *) echec "CSRF_TRUSTED_ORIGINS: « $origine » doit commencer par https://";; esac
    done
    [ -n "$(lire_env BACKUP_GPG_PASSPHRASE)" ] || alerte "BACKUP_GPG_PASSPHRASE absent : les sauvegardes ne seront pas chiffrées."
}

proteger_fichiers_prives() {
    # Fichiers privés: dossier créé si besoin et fermé à tout autre utilisateur que le propriétaire
    # (Apache n'en a pas besoin: seule l'application les délivre, après contrôle des droits).
    local prive; prive="$(lire_env PRIVATE_MEDIA_ROOT)"; prive="${prive:-$PROJET_DIR/private_media}"
    mkdir -p "$prive" && chmod 700 "$prive" && ok "fichiers privés protégés (chmod 700): $prive"
}
