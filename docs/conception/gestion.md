# La gestion (back-office)

> Régime : vivant (mis à jour avec le code). Remplace l'ancien `docs/backoffice.md`. Interface rendue côté serveur sous `/backoffice/` ; mots de l'interface : [vocabulaire.md](vocabulaire.md) ; rôles et enchaînements : [../parcours/bureau-et-roles.md](../parcours/bureau-et-roles.md) ; fonctionnement métier : [workflow.md](workflow.md).

## Qui entre, et ce qu'il voit

L'accès vient du **groupe de gestion** (page « Groupe de gestion », SUPERADMIN seulement), pas du rôle d'identité ni du mandat du Bureau. Une personne garde son espace consultant ou membre ; la bascule d'espace est dans son menu. Les vues sont protégées par `amee.access.area_required` : anonyme → connexion, sans le rôle → 403.

| Menu | SUPERADMIN | BUREAU | COMPTA |
|---|---|---|---|
| Tableau de bord, membres, bureaux membres, pourvoyeurs, consultants et missions, mises en relation, publications, newsletter, corbeille, tickets, signalements, sanctions, mandats | oui | oui | oui |
| Finance (paiements, transactions, dépenses) | oui | non | oui |
| Administration (paramètres du site, FAQ, référentiels du roster, file d'e-mails) | oui | oui | non |
| Audit financier (page et instantanés des écritures supprimées) | oui | non | non |
| Groupe de gestion | oui | non | non |

## Le menu, par groupe

| Groupe | Entrées |
|---|---|
| (haut) | Tableau de bord |
| Adhésions et membres | Membres AMEE · Bureaux membres · Pourvoyeurs d'emploi |
| Consultants et missions | Dossiers consultants · Appels et missions · Mises en relation |
| Contenus et communication | Publications · Messages reçus · Newsletter · Corbeille · Tickets d'assistance |
| Qualité | Signalements · Sanctions |
| Gouvernance | Mandats · Fonctions du Bureau |
| Finance (COMPTA, SUPERADMIN) | Paiements membres · Transactions et dépenses |
| Administration (BUREAU, SUPERADMIN) | Paramètres du site · File d'e-mails |
| Groupe de gestion (SUPERADMIN) | Groupe de gestion |

Les pastilles comptent ce qui attend une action. Le tableau de bord montre, dans l'ordre : les tâches à traiter (jusqu'à 4 par ligne, dont « dossiers qui vous sont confiés » pour un enquêteur), incidents récents, communications récentes (4), activité récente (5), repères et trésorerie.

## Les circuits

**Adhésion.** Le dossier arrive en attente → fiche membre : *Accepter* (envoi à la trésorerie) ou *Refuser* (motif obligatoire), en modales. La trésorerie enregistre adhésion et cotisation ; le paiement validé active l'adhésion. Un paiement hors plateforme se saisit : cotisation d'un membre existant (recherche par nom ou e-mail), nouveau membre (assistant en 4 étapes), cotisation d'un bureau membre.

**Roster (dossiers consultants).** Fiche du dossier : *Approuver* (bloqué tant que les paiements requis manquent) ou *Refuser* (motif obligatoire) ; menu d'actions : décision d'éligibilité, recommandation « Recommandé par l'AMEE », *Suspendre et demander une vérification* (motif transmis). La décision du Conseil est enregistrée par l'utilisateur connecté, à la date du jour (date et auteur conservés pour l'audit) ; un motif n'est exigé que pour un refus ou une soumission au Conseil.

**Pourvoyeurs.** Fiche : *Valider* / *Refuser* tant que le compte n'est pas validé ; menu : renvoyer le lien d'accès, *Suspendre l'accès* (motif) ou *Réactiver*.

**Appels, invitations, mises en relation.** « Appels et missions » : l'appel, ses invitations, les missions, le feedback (note et commentaire en modale), les signalements liés. « Mises en relation » : les demandes des pourvoyeurs aux consultants, pourvoyeurs à surveiller (plafond de demandes en attente), message de la demande en modale.

**Signalements → sanctions.** Un signalement déposé par le pourvoyeur ou le consultant d'une mission ouvre un **dossier** (« Signalements », par défaut seulement les dossiers non clos). Le dossier se lit dans l'ordre : le signalement, l'enquête, la décision, avec l'historique à droite. Le Bureau **affecte** un enquêteur (une personne du groupe de gestion) : il est prévenu par notification, e-mail et tâche du tableau de bord, et **seul lui** peut statuer : *sans suite* ou *confirmé* (rapport obligatoire). Une confirmation crée une sanction selon le nombre de sanctions des 12 derniers mois : 1 avertissement et surveillance, 2 suspension de 1 à 3 mois, 3 suspension jusqu'à l'examen du Conseil. « Sanctions » suit les effets : médiation, levée de suspension, décision du Conseil (modales). La personne visée ne voit ni le texte ni l'auteur ; elle n'est informée que d'une sanction.

**Tickets d'assistance.** Pas d'assignation : tout le groupe de gestion voit et répond. La liste indique **à qui est le tour** (« À répondre » / « En attente de l'utilisateur » / « Résolu ») ; le statut est automatique (première réponse du Bureau → en cours ; clore par le bouton, ou l'utilisateur par « Ma demande est résolue » ; un message de l'utilisateur rouvre). Pièces jointes privées possibles. Tickets internes entre membres du groupe.

**Publications (CMS).** Quatre familles (articles, ressources, opportunités, médiathèque : galeries, photos, vidéos), états Brouillon / Programmé / Publié, audience Public / Membres. Un contenu supprimé va à la **Corbeille** et y reste **30 jours** (restauration possible), puis est supprimé définitivement avec ses fichiers. La newsletter annonce les nouvelles publications et envoie les mises en avant du Bureau.

**Gouvernance.** Mandats (un seul actif ; mot du président à valider avant publication), fonctions du Bureau, organigramme d'un mandat.

**Finance et audit.** Transactions et dépenses ; suppression d'une écriture erronée par COMPTA ou SUPERADMIN (l'audit garde un instantané ; une cotisation supprimée clôt sa période). L'audit est réservé au SUPERADMIN.

## Conventions d'écran

Listes filtrables et paginées (25 lignes) avec raccourci « à traiter » ; fiches avec bouton retour et menu d'actions (trois points) ; décisions en modales ; saisies avec champs facultatifs indiqués ; choix dans une liste fermée connue = liste avec recherche. Détail des composants : [../charte-ui/charte-espaces-connectes.md](../charte-ui/charte-espaces-connectes.md).

## Dans le code

Routes : `backoffice/urls.py` · vues : `backoffice/*_views.py` (membres, qualité, trésorerie, CMS, organisations, groupe de gestion) · droits : `amee/access.py` · menu et surbrillance : `portals/context_processors.py` (`_MENU_GESTION`) · gabarits : `backoffice/templates/backoffice/` · commandes : [catalogue](../../backoffice/management/README.md).
