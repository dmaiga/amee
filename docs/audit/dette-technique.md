# Audit - Dette technique

Date: 2026-11-01
Perimetre: code de la branche `main` apres retrait de l'API (DRF, JWT, CORS) et passage a PostgreSQL / Django 5.2.

## Critique

### 1. Backoffice non protege
Constat verifie par test (client Django):
- Sans connexion, `/backoffice/cms/galleries/`, `/backoffice/mandats/` et `/backoffice/fonctions/` repondent 200. Creation, modification et suppression y sont possibles sans aucune verification.
- Avec un compte `CLIENT`, tout le backoffice repond 200: tresorerie, membres, roster, clients, CMS.
- Les vues n'ont que `@login_required`. Le decorateur `bureau_required` est commente sur `dashboard` et existe en double (`backoffice/web_views.py` et `portals/decorators.py`).
- Seule `roster_decision` controle un role.

Correction: un controle de role commun a tout le backoffice (middleware ou decorateur), qui autorise `SUPERADMIN` et `BUREAU`, et `COMPTA` pour la tresorerie. Ajouter des tests de permissions pour eviter la regression.

### 2. Mot de passe `changeMe` en dur
- `accounts/admin.py`: l'action de reinitialisation donne le meme mot de passe connu a tous les comptes.
- Mise à jour du 2026-12-06 : l'ancien seed de démonstration `portals/management/commands/seed_clients.py` a été supprimé; les comptes locaux de test sont dans `backoffice/management/commands/seed_comptes_test.py`, protégé par `DEBUG=True`.

Correction: mot de passe aleatoire envoye par email, ou lien de reinitialisation Django.

### 3. Migrations ignorees par git
Le `.gitignore` exclut `migrations/` et le depot n'en contient aucune. Chaque environnement genere les siennes, elles divergent et ne s'appliquent pas sur une base existante.

Correction: versionner les migrations (retirer `migrations/` du `.gitignore`).

## Elevee

### 4. Roles incoherents
`SECRETARIAT` et `ADMIN` sont testes dans le code (`portals/views.py:259`, `backoffice/permissions/roster.py`) mais absents de `ROLE_CHOICES`.

### 5. Moteur d'adhesion sans garde-fou
`appliquer_transaction` n'est appelee que par des services explicites. Une transaction validee par l'admin Django n'a aucun effet metier. Il faut un seul point d'entree pour valider une transaction.

### 6. `fail_silently=True` sur des emails d'acces
`backoffice/web_views.py:897`, `portals/views.py:144` et `portals/views.py:158`. Une panne SMTP laisse un compte cree sans alerte. L'email d'acces contient aussi une URL en dur (`https://amee.org/login/`).

### 7. XSS potentiel
`portals/templates/membres/article/detail.html:52` affiche `article.contenu|safe`. Un redacteur peut injecter du HTML malveillant.

### 8. Routes en double ou mal formees
- `backoffice/backoffice/tresorerie/paiement-bureau/...`
- `gallery_update` et `photo_delete` sans prefixe `cms/galleries/`
- `espace/articke/` (faute de frappe)

## Moyenne

### 9. Fichiers trop gros
- `backoffice/web_views.py`: 1967 lignes
- `portals/views.py`: 1674 lignes
- `web_public/views.py`: 289 lignes, imports redefinis plusieurs fois

### 10. Code mort et doublons
- pyflakes: 274 avertissements, dont 210 imports inutilises et plusieurs redefinitions (`timezone` importe 3 fois dans `web_views.py`; `roster/models.py` redefinit `__str__` et ses imports).
- `backoffice/views.py` et `backoffice/models.py` sont quasi vides.
- `models.txt` et `docs/2703_models.txt` sont des exports de modeles a ne pas maintenir a la main.

### 11. Couverture de tests insuffisante
3 tests seulement (tresorerie et adhesion). Rien sur le roster, les missions, les interactions, la qualite, ni les permissions.

### 12. Reglages de securite de deploiement
`manage.py check --deploy` donne 5 avertissements (cookies securises, HSTS, SSL). Normal en developpement, a traiter avant la production.

### 13. Reglages divers
- `settings.py` cree le dossier `media/` a l'import.
- `TIME_ZONE = 'UTC'` pour une application en francais.
- Les docstrings d'`asgi.py` et `wsgi.py` pointent vers la documentation Django 6.0.
- L'email de contact (`contact@amee-ml.com`) est en dur dans `web_public/views.py`.

## Basse

### 14. Nommage
Melange francais / anglais (`bo_enrolement_dashboard`, `enroulement_paiement` avec faute d'orthographe).

## Ordre de correction propose

1. Protection du backoffice par role (point 1) avec tests de permissions.
2. Mots de passe aleatoires (point 2) et migrations versionnees (point 3).
3. Un seul point d'entree pour valider une transaction (point 5), puis rôles, routes et emails (points 4, 6, 8).
4. Correction du `|safe` (point 7).
5. Decoupage des gros fichiers et suppression du code mort (points 9 et 10), puis augmentation des tests (point 11).
6. Mise a jour de `docs/` une fois le comportement stabilise.
