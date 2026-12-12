# Conception : navigation du membre et du consultant

**État : livré (lots 13 et 14), voir [lots livrés](../archive/lots-livres.md).** S'appuie sur [identite-visibilite-acces.md](identite-visibilite-acces.md) (profil privé, bascule d'espace), [messagerie.md](messagerie.md) et [charte-pages-formulaires.md](charte-pages-formulaires.md). Vocabulaire : [../vocabulaire.md](../vocabulaire.md). Remplace le menu décrit dans le parcours [membre-consultant](../parcours/membre-consultant.md) une fois validé.

## Constat (état du code)

Le menu actuel ([base_espace.html](../../portals/templates/base_espace.html)) a quatre blocs :

| Bloc | Entrées | Visible par |
|---|---|---|
| Général | Accueil, Mon profil | Tous |
| Espace travail | Ressources, Articles, Opportunités, Appels à mission | Tous |
| Consultant | Invitations, Messagerie, **Assistance**, Mes signalements, Réseau, Mises en relation, Mes missions | Consultants validés seulement |
| Administration | Espace Bureau | Membres actifs du Bureau |

Problèmes :
- **Un membre n'a pas d'assistance** : l'entrée est dans le bloc consultant.
- **Le bloc Consultant mélange tout** : sept entrées sans ordre (assistance entre messagerie et signalements, réseau après).
- **« Appels à mission » est rangé avec les contenus éditoriaux**, alors que c'est le travail du consultant.
- **« Espace Bureau » est un lien du menu** : l'accès à la gestion apparaît comme une fonction du consultant (défaut d'architecture déjà décidé : bascule d'espace).
- **Le libellé « Espace membre-consultant » encombre l'en-tête** et le logo manque.
- **Un seul menu pour des situations très différentes** : candidat en attente d'examen, membre actif, candidat au roster, consultant validé.

## Les situations à servir

| Situation | Ce dont la personne a besoin |
|---|---|
| Candidat à l'adhésion | Voir où en est son dossier et la prochaine action; contacter l'assistance |
| Membre actif | Contenus de la communauté, profil, candidature au roster, assistance |
| Candidat au roster | Suivre l'évaluation, corriger son dossier, demander un réexamen |
| Consultant validé | Invitations, missions, appels à mission, réseau, mises en relation, messagerie |

## Menu cible

Le menu **s'adapte à la situation** : on ne montre que ce qui sert maintenant, sans entrées grisées.

```
[Logo AMEE]
[ Espace actif ▾ ]                       ← bascule (si accès à la gestion)
Accueil
Mon profil                               (+ badge « Profil privé » si actif)
── Communauté ──
Articles
Opportunités
Ressources
── Mon activité ──          (consultant validé)
Appels à mission
Invitations              (+ pastille)
Mes missions             (+ pastille)
── Mon réseau ──            (consultant validé)
Réseau
Mises en relation        (+ pastille)
Messagerie               (+ pastille)
── Aide ──
Assistance                               (tous)
Mes signalements         (consultant validé)
```

| Situation | Ce que le menu affiche |
|---|---|
| Candidat à l'adhésion | Accueil (son dossier), Mon profil, Articles, Ressources, Assistance |
| Membre actif | Accueil, Mon profil, Communauté, Appels à mission (lecture seule), Assistance. L'accueil propose « Devenir consultant ». |
| Candidat au roster | Idem membre actif; l'accueil montre l'étape de l'évaluation et la prochaine action |
| Consultant validé | Menu complet |

Les blocs sont classés **dans l'ordre du travail** : trouver un appel, répondre à une invitation, suivre la mission; puis le réseau, les mises en relation et les échanges.

### En-tête

- Le **logo** remplace « (Espace membre-consultant) ».
- La **bascule d'espace** est en haut de la barre latérale, visible seulement pour une personne qui a accès à la gestion : l'espace actif avec bordure, l'autre proposé dans la liste. « Espace Bureau » n'est plus un lien du menu.
- Le menu du compte (avatar) regroupe : Mon profil, visibilité (visible ou privé), Déconnexion.

## Accueil (tableau de bord)

Orienté actions, par situation :

- **Profil privé actif** : message en tête, avec le bouton « Rendre mon profil visible » (texte dans [identite-visibilite-acces.md](identite-visibilite-acces.md)).
- **Candidat** : étape courante du dossier, pièces attendues, prochaine action.
- **Membre actif** : dernières publications, appel à devenir consultant.
- **Consultant** : blocs « Invitations à traiter », « Missions en cours », « Mises en relation en attente », « Messages non lus », complétude du profil. Un bloc sans élément propose l'action suivante (« Parcourir les appels à mission »).

## User stories

- En tant que membre, je trouve l'assistance dans mon menu dès mon arrivée.
- En tant que candidat à l'adhésion, je ne vois que ce qui concerne mon dossier, sans entrées inaccessibles.
- En tant que consultant, mon menu suit mon travail : appel, invitation, mission.
- En tant que consultant membre de l'équipe de gestion, je bascule vers la gestion par une liste en haut du menu, et je ne vois jamais le backoffice dans mes pages de consultant.
- En tant que consultant en profil privé, je le sais en permanence et je peux en sortir en un clic.
- En tant que membre, je vois comment devenir consultant et où en est ma candidature.

## Décisions prises

1. **Assistance dans le bloc « Aide », visible par tous**, y compris le candidat à l'adhésion.
2. **Menu adapté à la situation**, pas un menu unique avec des entrées masquées ou grisées.
3. **Cinq blocs seulement** : Communauté, Mon activité, Mon réseau, Aide, plus Accueil et Profil en tête.
4. **« Appels à mission » passe dans « Mon activité »**, avec les invitations et les missions. À confirmer : un membre non consultant ne peut pas candidater, il n'a donc pas besoin de l'entrée.
5. **« Espace Bureau » quitte le menu** au profit de la bascule d'espace.
6. **Un seul gabarit de menu** piloté par la situation de la personne, partagé par toutes les pages de l'espace (corrige aussi le gabarit du backoffice injecté dans les pages d'assistance, de messagerie et de signalement).

7. **Membre actif : appels à mission publics en lecture seule**, pour comprendre ce que lui apporterait le roster. Le bouton de candidature est absent, remplacé par « Devenir consultant ».
8. **« Mes signalements » reste une entrée du menu, sous « Aide ».** Un lien caché dans la fiche de mission serait plus difficile d'accès pour quelqu'un qui doit signaler un problème.
9. **Le candidat à l'adhésion est dans l'espace, pas sur le site public** (décision du 2026-12-09, qui remplace la première version). Il lit les articles et les ressources non réservées aux membres, a son profil et l'assistance, sans limite avant validation. Seules les fonctions de consultant et de mission lui sont fermées : parcours consultant, appels à mission, invitations, réseau, messagerie. S'il frappe à une de ces portes, il est ramené à son dossier sans message d'erreur.
