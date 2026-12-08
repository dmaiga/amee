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
| Parametres du site et file d'e-mails | Oui | Oui | Non |

- Les comptes `POURVOYEUR`, `MEMBER`, `CONSULTANT` et `VISITEUR` n'ont pas acces au backoffice. Le role `SECRETARIAT` n'est pas utilise. Le Bureau, la comptabilite et le superadministrateur peuvent valider un profil roster ; le paiement doit avoir ete enregistre par la tresorerie. Le Bureau n'a pas acces aux ecrans de tresorerie.
- La page `/backoffice/tresorerie/audit/` et les instantanes d'audit sur le detail d'une transaction sont reserves au role `SUPERADMIN` (et au superuser systeme). La COMPTA peut enregistrer et supprimer une ecriture, mais ne peut pas consulter ces traces.
- Les demandes de mise en relation sont consultees sous `/backoffice/demandes-contact/` par le Bureau, COMPTA et SUPERADMIN : statut, pourvoyeur, consultant, mission, volume de demandes et message. Les autres roles recoivent une erreur 403.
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
- `/backoffice/tresorerie/transactions/<transaction_id>/supprimer/` (`POST`)
  - suppression d'une ecriture erronnee par la COMPTA ou le SUPERADMIN; l'audit conserve un instantane. Si l'ecriture est une cotisation, la periode de cotisation qu'elle a creee est cloturee.
- `/backoffice/tresorerie/audit/`
  - historique des creations, validations, suppressions et clotures de periode; SUPERADMIN seulement.
- `/backoffice/tresorerie/depense/`
  - saisie d'une depense (`SORTIE`).

Routes complementaires de paiement bureau:
- `/backoffice/tresorerie/paiement-bureau/`
- `/backoffice/tresorerie/paiement-bureau/<organisation_id>/`

Les anciens chemins contenant deux fois `backoffice/` redirigent vers ces routes.

## 4. Espace membres

- `/backoffice/membres/`
  - liste des fiches d'adhesion `Membership` (les pourvoyeurs d'emploi se gerent dans leur propre espace, ci-dessous).
  - filtre par statut d'adhesion.
- `/backoffice/membres/<user_id>/`
  - detail membre, adhesion, periodes d'adhesion, derniere transaction et statut roster.

## 5. Clients / pourvoyeurs

- `/backoffice/pourvoyeurs/` : liste des profils pourvoyeurs, avec filtres de verification.
- `/backoffice/pourvoyeurs/<pk>/` : fiche du pourvoyeur, missions et collaborations.
- `/backoffice/pourvoyeurs/<pk>/valider/` : action de validation historique; une inscription publique est deja activee par la confirmation de l'email.
- `/backoffice/pourvoyeurs/<pk>/renvoyer-acces/` (`POST`) : renvoi du lien de definition du mot de passe.
- `/backoffice/pourvoyeurs/<pk>/refuser/` : refus du profil.
- `/backoffice/pourvoyeurs/<pk>/suspendre/` (`POST`) : suspension ou reactivation par le Bureau.

## 6. Espace roster

- `/backoffice/roster/`
  - liste des profils consultants, filtre par statut et par domaine d'expertise; affiche les modifications recentes et des signaux non bloquants sur les termes libres « Autre ».
- `/backoffice/roster/<profil_id>/`
  - detail d'un profil et historique des modifications apres validation.
- `/backoffice/roster/<profil_id>/decision/` (`POST`)
  - action `valider` ou `refuser` (motif requis en cas de refus).
- `/backoffice/roster/<profil_id>/demander-verification/` (`POST`)
  - suspend la visibilite d'un profil valide et demande une nouvelle verification complete avec motif.

## 7. Missions et suivi

- `/backoffice/missions/`
  - liste des appels a mission, des invitations et des missions confirmees, avec compteur d'incidents.
- `/backoffice/missions/<mission_id>/`
  - detail d'un appel a mission + invitations, missions, feedbacks et incidents (avec lien vers le dossier de chaque incident).
- `/backoffice/contacts/<contact_id>/demander-feedback/`
  - declenche l'email de demande de retour d'experience si la mission est terminee et que la demande n'est pas deja partie (elle part automatiquement a la fin de la mission).

## 8. Qualite et incidents

- `/backoffice/qualite/incidents/`
  - liste des signalements et incidents (filtre par statut).
- `/backoffice/qualite/incidents/<incident_id>/`
  - dossier d'un incident: declaration (categorie, description, auteur), personne visee, instruction, sanction et journal des actions du Bureau (qui, quoi, quand).
- `/backoffice/qualite/feedback/<feedback_id>/`
  - detail du feedback donne par le pourvoyeur d'emploi.
- `/backoffice/qualite/sanctions/` et `/backoffice/qualite/sanctions/<sanction_id>/`
  - liste des sanctions (consultants et pourvoyeurs) et actions du Bureau: mediation, levee de suspension, decision du Conseil.
- `/backoffice/qualite/incidents/<incident_id>/affecter/`
  - affectation de l'enqueteur.
- `/backoffice/qualite/incidents/<incident_id>/statuer/`
  - cloture de l'incident par l'enqueteur: non-lieu ou creation d'une sanction.

Les signalements sont deposes par le pourvoyeur ou le consultant d'une mission (voir [workflow.md](workflow.md), section 11). Les tickets d'assistance se traitent sous `/tickets/` et les parametres du site (dont les durees de conservation) sous `/backoffice/parametres/`.

## 9. CMS interne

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

## 10. Organisations

- `/backoffice/organisations/`
  - liste avec derniere cotisation calculee.
- `/backoffice/organisations/create/`
  - creation organisation.
- `/backoffice/organisations/<organisation_id>/`
  - detail + dernieres transactions ; le Bureau et COMPTA peuvent saisir la date réelle d'affiliation. Une date importée reste non vérifiée jusqu'à cette saisie et n'est pas annoncée publiquement.
- `/backoffice/organisations/<organisation_id>/edit/`
  - edition organisation, puis redirection vers paiement bureau.

## 11. Fichiers de reference

- Routes web: `backoffice/urls.py`
- Vues web: `backoffice/web_views.py`
- Service tresorerie: `tresorerie/services.py`
- Permissions:
  - `amee/access.py`
  - `backoffice/permissions/roster.py`
