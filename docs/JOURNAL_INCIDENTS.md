# Journal d'incidents

> Profil : DevOps. Régime : journal (ajout seul, sauf le compteur n et les règles actives).

Index de toutes les erreurs : développement, outillage, production. Une erreur de développement, même mineure, est un incident, sans post-mortem. Le journal démarre vide.

## Comment écrire
- Ajouter la ligne au moment de l'erreur, pas en fin de session.
- Format d'une ligne : `date | motif | symptôme | cause | correctif | n`
- `motif` : identifiant court en kebab-case. Chercher d'abord le motif existant : s'il existe, incrémenter `n` au lieu de créer une ligne.
- Une cellule ne contient jamais le caractère `|` : écrire « pipe » ou décrire la commande.
- En écrivant une ligne, ajouter une règle active d'une ligne (« ne pas faire X, faire Y ») s'il n'y en a pas déjà une pour ce motif.
- Promotion : à `n = 3`, la règle passe dans rules/CONVENTIONS.md, section « Règles promues », écrite sans date avec un lien vers la ligne, la ligne est marquée « promu » et la règle active est retirée d'ici. Incident de sécurité ou de perte de données : promu dès la première occurrence.
- Incident de production : en plus, un post-mortem daté dans le dossier des audits du projet (docs/audit/), sans coupable, et une ligne ici qui y renvoie.

## Règles actives
<vide>

## Historique
| date | motif | symptôme | cause | correctif | n |
|---|---|---|---|---|---|
| 2026-12-11 | nom-relation-inverse-faux | la recherche texte et le filtre secteur de l'annuaire pourvoyeur levaient FieldError | related_name écrit « secteurs_structurees » au lieu de « secteurs_structures » | nom corrigé dans pourvoyeur_expert_views.py, test de navigation vert | 1 |
| 2026-12-11 | sed-bsd-macos | sed -i sans suffixe refusé | sed de macOS exige un argument après -i | utiliser l'outil Edit | 1 |
| 2026-12-12 | boucle-redirection-login | trop de redirections sur /login/ après retrait de l'accès de gestion d'une personne connectée | redirect_user_by_role renvoyait vers login pour un compte au rôle BUREAU sans accès ni espace, et login renvoyait vers redirect_user_by_role | le login déconnecte le compte et affiche un message quand aucun espace n'est ouvrable ; test ajouté | 1 |
| 2026-12-12 | affectation-relation-inverse | erreur 500 sur la liste des missions du consultant (RelatedObjectDoesNotExist, candidature sans invitation) | affectation de None à l'accesseur inverse d'une relation un-pour-un, qui n'est pas mis en cache puis relu en base | liste des missions déjà suivies calculée à part, sans toucher à l'accesseur ; test de régression ajouté | 1 |
