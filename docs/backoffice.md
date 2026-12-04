# Documentation Backoffice AMEE

Ce document couvre l'interface web backoffice (templates Django) exposee sous `/backoffice/`.

## 1. Acces et securite

- Prefixe global: `/backoffice/` (configure dans `amee/urls.py`).
- Ecran de connexion: `/login/`.
- Les vues du backoffice sont protegees par `amee.access.area_required`. Un visiteur anonyme est renvoye vers la connexion ; un compte sans le role requis recoit une erreur 403.
- La matrice des droits validee pour le backoffice est la suivante :

| Espace | SUPERADMIN | BUREAU | COMPTA |
|---|---|---|---|
| Tableau de bord | Oui | Oui | Oui |
| Tresorerie | Oui | Non | Oui |
| Membres | Oui | Oui | Oui |
| Bureau, roster, pourvoyeurs, missions, qualite, CMS | Oui | Oui | Oui |

- Les comptes `CLIENT`, `MEMBER`, `CONSULTANT` et `VISITEUR` n'ont pas acces au backoffice. Le role `SECRETARIAT` n'est pas utilise. Le Bureau, la comptabilite et le superadministrateur peuvent valider un profil roster ; le paiement doit avoir ete enregistre par la tresorerie. Le Bureau n'a pas acces aux ecrans de tresorerie.
- Les demandes de mise en contact sont consultees sous `/backoffice/demandes-contact/` par le Bureau, COMPTA et SUPERADMIN : statut, pourvoyeur, consultant, mission, volume de demandes et message. Les autres roles recoivent une erreur 403.
- Sur la fiche d'un pourvoyeur valide ou d'un membre actif, un bouton POST permet de renvoyer un lien de definition de mot de passe. Le resultat de l'envoi est affiche ; aucun nouveau compte n'est cree.

Les images publiques des articles et galeries utilisent des miniatures WebP derivees (640 px pour les cartes, 96 px disponibles pour les petits formats). Elles sont creees au premier affichage ; `python manage.py regenerer_miniatures` les prepare en lot et `--force` les recalcule. Les fichiers originaux ne sont pas reecrits.

Les formulaires longs du portail reprennent les champs texte pendant 24 h sur l'appareil. Les pieces jointes, notamment CV et diplomes, ne sont pas stockees dans le brouillon et doivent etre selectionnees a nouveau. Le formulaire l'indique a l'utilisateur.

## 2. Tableau de bord

- `/backoffice/dashboard/`
- KPIs exposes:
  - membres actifs
  - consultants valides
  - dossiers roster en attente
  - taux de conversion membre -> consultant
  - solde de tresorerie
  - entrees des 30 derniers jours
  - missions ouvertes
  - nombre total de mises en relation
  - incidents a traiter

## 3. Tresorerie et enrolement

- `/backoffice/tresorerie/dashboard/`
  - suivi des individus et bureaux a jour / a relancer.
- `/backoffice/tresorerie/paiement/`
  - saisie paiement individuel (`FULL`, `ADHESION`, `COTISATION`).
- `/backoffice/tresorerie/transactions/`
  - liste des transactions + filtres + soldes.
- `/backoffice/tresorerie/transactions/<transaction_id>/`
  - detail transaction.
- `/backoffice/tresorerie/depense/`
  - saisie d'une depense (`SORTIE`).

Routes complementaires de paiement bureau:
- `/backoffice/tresorerie/paiement-bureau/`
- `/backoffice/tresorerie/paiement-bureau/<organisation_id>/`

Les anciens chemins contenant deux fois `backoffice/` redirigent vers ces routes.

## 4. Espace membres

- `/backoffice/membres/`
  - liste reseau AMEE + clients externes
  - filtre optionnel par role.
- `/backoffice/membres/<user_id>/`
  - detail membre, adhesion, derniere transaction, statut roster.

## 5. Espace roster

- `/backoffice/roster/`
  - liste des profils consultants, filtres par statut et par domaine d'expertise parmi les 20 choix du formulaire consultant ; accessible au Bureau et à COMPTA.
- `/backoffice/roster/<profil_id>/`
  - detail d'un profil.
- `/backoffice/roster/<profil_id>/decision/` (`POST`)
  - action `valider` ou `refuser` (motif requis en cas de refus).

## 6. Missions et suivi

- `/backoffice/missions/`
  - liste missions avec compteur d'incidents signales.
- `/backoffice/missions/<mission_id>/`
  - detail mission + contacts associes + feedback/incidents.
- `/backoffice/contacts/<contact_id>/demander-feedback/`
  - declenche l'email de demande de feedback si mission terminee.

## 7. Qualite et incidents

- `/backoffice/qualite/incidents/`
  - liste des incidents.
- `/backoffice/qualite/feedback/<feedback_id>/`
  - detail feedback client.
- `/backoffice/qualite/incidents/<incident_id>/affecter/`
  - affectation de l'enqueteur.
- `/backoffice/qualite/incidents/<incident_id>/statuer/`
  - cloture incident et creation eventuelle d'un signalement.

## 8. CMS interne

- Dashboard:
  - `/backoffice/cms/`
- Articles:
  - `/backoffice/cms/articles/`
  - `/backoffice/cms/articles/create/`
  - `/backoffice/cms/articles/<article_id>/`
  - `/backoffice/cms/articles/<article_id>/edit/`
- Ressources:
  - `/backoffice/cms/ressources/`
  - `/backoffice/cms/ressources/create/`
  - `/backoffice/cms/ressources/<ressource_id>/`
  - `/backoffice/cms/ressources/<ressource_id>/edit/`
- Opportunities:
  - `/backoffice/cms/opportunities/`
  - `/backoffice/cms/opportunities/create/`
  - `/backoffice/cms/opportunities/<opportunity_id>/`
  - `/backoffice/cms/opportunities/<opportunity_id>/edit/`

## 9. Organisations

- `/backoffice/organisations/`
  - liste avec derniere cotisation calculee.
- `/backoffice/organisations/create/`
  - creation organisation.
- `/backoffice/organisations/<organisation_id>/`
  - detail + dernieres transactions ; le Bureau et COMPTA peuvent saisir la date réelle d'affiliation. Une date importée reste non vérifiée jusqu'à cette saisie et n'est pas annoncée publiquement.
- `/backoffice/organisations/<organisation_id>/edit/`
  - edition organisation, puis redirection vers paiement bureau.

## 10. Fichiers de reference

- Routes web: `backoffice/urls.py`
- Vues web: `backoffice/web_views.py`
- Service tresorerie: `tresorerie/services.py`
- Permissions:
  - `amee/access.py`
  - `backoffice/permissions/roster.py`
