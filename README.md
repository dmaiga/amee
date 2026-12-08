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

Voir : `docs/workflow.md`

## Backoffice (Interface Web)

Le projet expose une interface backoffice serveur (templates Django):

- URL racine: `/backoffice/`
- Connexion: `/backoffice/login/`
- Tableau de bord: `/backoffice/dashboard/`

Documentation detaillee:

- `docs/backoffice.md`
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
