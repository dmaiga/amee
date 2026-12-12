# AMEE Platform

Plateforme backend de gestion du réseau d'experts AMEE.

L'application permet de gérer :

- les adhésions membres
- la validation des experts (Roster)
- la publication de besoins clients
- la mise en relation client-consultant
- le suivi des collaborations
- la trésorerie (adhésions, cotisations, dons et charges)

AMEE agit comme un tiers de confiance facilitant les mises en relation
sans intervenir dans la gestion contractuelle des missions.

---

## Stack Technique

- Django
- Authentification par session
- PostgreSQL
- pytest (tests)

---

## Architecture

### Apps principales

- `accounts` : utilisateurs, rôles et authentification
- `memberships` : état d'adhésion (activation, expiration, actif/inactif)
- `tresorerie` : transactions comptables et moteur d'adhésion/cotisation
- `roster` : validation des consultants
- `missions` : besoins exprimés par les clients
- `interactions` : mise en relation et suivi
- `quality_control` : gestion des feedbacks et incidents
- `cms` : gestion des contenus (articles, ressources, opportunités)

---

## Workflow

`Transaction ADHESION (VALIDEE)` -> création/liaison membre + ID `MEM-YYYY-XXX`  
`Transaction COTISATION (VALIDEE)` -> activation ou renouvellement adhésion (+365 jours)

Voir : `docs/conception/workflow.md`

## Backoffice (Interface Web)

Le projet expose une interface backoffice serveur (templates Django):

- URL racine: `/backoffice/`
- Connexion: `/backoffice/login/`
- Tableau de bord: `/backoffice/dashboard/`

Documentation detaillee:

- `docs/conception/gestion.md` — la gestion (accès, menu, circuits).
- `backoffice/management/README.md` — catalogue central des commandes de gestion du projet.
- `TODO.md` — aucun lot ouvert (lots 1 à 12 livrés); le reste à faire (exploitation) est dans `docs/audit/suivi-ecarts-restants.md`.

---

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # puis adapter SECRET_KEY et les accès PostgreSQL
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Tests :

```bash
pytest
```

---

## CSS et fichiers statiques

Le projet n'utilise **pas** le paquet `django-tailwind` : la commande `python manage.py tailwind build` n'existe pas ici. Tailwind et DaisyUI sont compilés avec npm, dans le dossier `theme/` (Node.js requis).

```bash
npm ci --prefix theme            # une seule fois (installe les dépendances)
npm --prefix theme run build     # compile le CSS des espaces connectés et du backoffice
npm --prefix theme run watch     # développement : recompile à chaque modification
```

À relancer après toute modification de classes dans les gabarits de `portals/`, `backoffice/` ou `theme/`, ou de `theme/static_src/css/app.css`. Le fichier généré `theme/static/theme/css/app.css` est suivi dans git : il faut le commiter avec le changement. Détails : [theme/README.md](theme/README.md).

Le CSS du site public (`web_public/static/web_public/css/amee.css`) est un fichier écrit à la main : il n'y a rien à compiler, on le modifie directement.

Pour rassembler les fichiers statiques (production, ou pour voir un changement avec `DEBUG=False`) :

```bash
python manage.py collectstatic --noinput
```

Le dossier `staticfiles/` est généré et ignoré par git. Après un changement de CSS ou de JavaScript, redémarrer le serveur et recharger la page avec Ctrl+F5 : les adresses des fichiers sont versionnées, mais le navigateur peut garder l'ancienne version.

Ordre habituel lors d'un déploiement : `git pull`, `python manage.py migrate`, `npm --prefix theme run build` si le CSS des espaces connectés a changé (sinon le fichier suivi dans git suffit), `python manage.py collectstatic --noinput`, puis redémarrage de l'application. Voir [docs/deploy.md](docs/deploy.md).
 