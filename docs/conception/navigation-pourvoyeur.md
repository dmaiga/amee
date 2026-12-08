# Conception : navigation du pourvoyeur

**État : brouillon de conception, à valider avant tout code.** Complète [../parcours/pourvoyeur-client.md](../parcours/pourvoyeur-client.md) sans le remplacer. Vocabulaire : [../vocabulaire.md](../vocabulaire.md).

## Constat

Le menu actuel est :

| Entrée | Contenu réel |
|---|---|
| Tableau de bord | Résumé |
| Appels à mission | Les missions que le pourvoyeur publie |
| Trouver un consultant | Annuaire des consultants visibles |
| **Missions et invitations** | **Trois choses mélangées** : collaborations suivies, candidatures reçues aux appels publics, demandes de mise en relation envoyées |
| Feedbacks, Messagerie, Assistance, Mes signalements | Outils |

« Appels à mission » et « Missions et invitations » portent des noms presque identiques pour des objets différents. Le pourvoyeur ne sait pas où chercher la réponse à « qui m'a répondu ? » ou « où en est ma demande ? ». Le menu reflète l'organisation technique (une vue par modèle), pas ses questions.

## Les questions du pourvoyeur

1. J'ai un besoin : **comment le publier et suivre les réponses ?**
2. Je cherche quelqu'un : **comment trouver un consultant et le solliciter ?**
3. J'ai sollicité ou été sollicité : **où en sont mes échanges ?**
4. Une collaboration est en cours ou terminée : **comment la suivre et donner mon retour ?**

## Proposition : trois entrées distinctes pour l'activité

| Entrée | Réponse à | Contenu |
|---|---|---|
| **Mes missions** | « J'ai un besoin » | Création et clôture de missions. Chaque mission a sa fiche avec ses candidatures, ses documents et les consultants à qui elle a été partagée. |
| **Mes demandes** | « J'ai sollicité » | Demandes de mise en relation envoyées (avec ou sans mission) et leur état : en attente, acceptée, refusée, accès retiré. |
| **Collaborations** | « Ça avance » | Mises en relation acceptées et missions en cours ou terminées : coordonnées partagées, relances, clôture, retour d'expérience. |

Les **candidatures** aux appels publics ne forment plus une entrée : elles apparaissent dans la fiche de la mission concernée, avec un compteur « nouvelles candidatures » dans la liste.

« Invitations » (partager une mission à un consultant précis) devient une **action** de la fiche mission et de la fiche consultant, pas une page à part. Le suivi des invitations est dans la fiche mission.

### Menu cible

```
Tableau de bord
── Besoin ──
Mes missions            (+ pastille : nouvelles candidatures)
Trouver un consultant
── Suivi ──
Mes demandes            (+ pastille : réponses reçues)
Collaborations
Retours d'expérience
── Échanges ──
Messagerie              (+ pastille : non lus)
── Aide ──
Assistance
Mes signalements
```

Les titres de section remplacent « Menu Principal ». Les pastilles disent au pourvoyeur où agir sans ouvrir chaque page.

## Tableau de bord

Orienté actions, comme décidé dans le parcours validé. Quatre blocs, chacun avec son lien :
- missions ouvertes et nouvelles candidatures ;
- réponses reçues à mes demandes ;
- collaborations en cours à suivre ou à clôturer ;
- retours d'expérience à donner.

Aucun bloc vide sans guide : un bloc sans élément propose l'action suivante (« Publier une mission », « Trouver un consultant »).

## Principes de page

- Un titre de page = le libellé du menu. Plus de « Suivi des missions et des invitations ».
- Les listes sont découpées en cartes ou sections séparées (voir la charte des pages à venir), jamais plusieurs tableaux empilés sur une seule page.
- Les statuts s'écrivent en français courant (« En attente du consultant »), pas en majuscules techniques (« EN ATTENTE », « SANS SUITE »).

## User stories

- En tant que pourvoyeur, je publie une mission et je vois sur sa fiche qui a candidaté, sans chercher ailleurs.
- En tant que pourvoyeur, je partage une mission à un consultant depuis sa fiche, et je vois si l'invitation est vue ou acceptée.
- En tant que pourvoyeur, je retrouve toutes mes demandes de mise en relation et leur réponse sur une seule page.
- En tant que pourvoyeur, je suis alerté par une pastille quand une réponse ou une candidature arrive.
- En tant que pourvoyeur, je clôture une collaboration et je donne mon retour depuis la même page.
- En tant que pourvoyeur, je n'ai jamais deux entrées de menu qui semblent faire la même chose.

## Décisions prises

1. **« Mes demandes » et « Collaborations » restent deux pages.** Une demande attend la réponse du consultant; une collaboration est acceptée et se suit dans la durée. Dans « Mes demandes », une demande acceptée affiche un lien « Voir la collaboration ».
2. **« Retours d'expérience » reste une entrée de menu, avec une pastille** pour ceux qui restent à donner. Le retour se donne depuis la collaboration terminée. Si le menu devient trop chargé, c'est la première entrée à retirer, en gardant le bloc du tableau de bord.
3. **Libellé « Mes missions »** dans l'espace. « Appel à mission » reste le terme du site public et du titre d'une fiche de mission publiée.
4. **Pourvoyeur restreint ou suspendu : toutes les entrées restent visibles en lecture seule.** Seuls les boutons d'action (publier, inviter, demander, écrire) sont désactivés, avec la raison affichée. Il peut toujours ouvrir un ticket d'assistance.
