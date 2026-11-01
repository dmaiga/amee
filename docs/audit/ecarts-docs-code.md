# Audit - Ecarts entre la documentation et le code

Date: 2026-11-01
Perimetre: `docs/workflow.md` et `docs/backoffice.md` compares au code de la branche `main` (commit 3dbe1f9 + refonte sans API).

## 1. Workflow (`docs/workflow.md`)

| Doc | Code | Gravite |
|---|---|---|
| Au passage `BROUILLON -> VALIDEE`, le moteur cree le membre et applique la cotisation. | Plus rien n'est automatique. `Transaction.save()` ne verifie que l'email. La logique est dans `appliquer_transaction` (`tresorerie/services.py`), appelee explicitement par `TresorerieService` et `transaction_ajuster`. Valider une transaction depuis l'admin Django ne declenche rien. | Elevee |
| Une cotisation validee avant l'adhesion est appliquee lors de la validation de l'adhesion. | La cotisation s'applique d'elle-meme. L'adhesion n'a pas de logique de rattrapage. Meme resultat, mecanisme different. | Faible |
| Roles: `CLIENT`, `MEMBER`, `CONSULTANT`. | Il existe aussi `SUPERADMIN`, `BUREAU`, `COMPTA`, `VISITEUR`. | Faible |
| Le Bureau valide ou refuse les candidatures roster. | Le code autorise `SECRETARIAT`, `BUREAU`, `SUPERADMIN`. Le role `SECRETARIAT` n'existe pas dans `ROLE_CHOICES`: personne ne peut l'avoir. | Moyenne |
| Un incident peut mener a une surveillance ou une suspension. | Conforme (`IncidentReview` met `statut_qualite` a `SURVEILLANCE` ou `SUSPENDU`). | - |

## 2. Backoffice (`docs/backoffice.md`)

- **Connexion**: `/backoffice/login/` n'existe pas. La connexion est `/login/`.
- **Securite**: le doc dit que la majorite des vues sont protegees par `@login_required`. Faux dans les deux sens: voir `dette-technique.md`, point 1.
- **Roles**: aucune indication de qui peut faire quoi, sauf pour la decision roster.
- **Routes absentes du doc**:
  - clients: liste, detail, valider, refuser;
  - galeries et photos du CMS;
  - mandats, affectations et fonctions du bureau;
  - `tresorerie/paiement/cotisation`, `tresorerie/paiement/activation/<id>/`, `tresorerie/transactions/<id>/ajuster/`.
- **Routes mal formees dans le code**:
  - `gallery_update` est sur `<int:pk>/modifier/` et `photo_delete` sur `photo/<int:pk>/supprimer/`, sans le prefixe `cms/galleries/`;
  - `/backoffice/backoffice/tresorerie/paiement-bureau/...`: le doc le signale comme une particularite, c'est un bug de route.
- **Tableau de bord**: la liste des KPIs correspond au code.
- **Fichiers de reference**: `backoffice/permissions/roles.py` et l'API tresorerie n'existent plus (corrige dans `docs/backoffice.md`).

## 3. Corrections deja appliquees

- Suppression des references a l'API tresorerie et a `permissions/roles.py` dans `docs/backoffice.md`.
- Suppression de la section "Documentation API" du `README.md`.

## 4. Reste a faire

- Reecrire la section adhesion/cotisation de `workflow.md` pour decrire `appliquer_transaction`.
- Ajouter dans `backoffice.md` les routes clients, galeries, mandats et fonctions, et une matrice role -> ecrans.
- Corriger l'URL de connexion.
- Relire les deux documents apres la correction des routes et des permissions.

## 5. Point a verifier

`docs/2703_models.txt` est suivi par git mais n'est plus dans le dossier de travail. Verifier s'il doit etre restaure ou supprime du suivi.
