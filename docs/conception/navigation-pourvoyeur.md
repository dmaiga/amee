# Conception : navigation du pourvoyeur

**État : livré (lot 18), voir [lots livrés 18 à 24](../archive/lots-livres-18-24.md).** Complète [../parcours/pourvoyeur-client.md](../parcours/pourvoyeur-client.md) sans le remplacer. Les mots de l'interface suivent [../vocabulaire.md](../vocabulaire.md) : appel à mission, candidature, invitation, mise en relation, mission (réservé à la collaboration confirmée).

## Constat

| Entrée actuelle | Contenu réel |
|---|---|
| Tableau de bord | Résumé |
| Appels à mission | Les appels que le pourvoyeur publie |
| Trouver un consultant | Annuaire des consultants visibles |
| **Missions et invitations** | **Trois choses mélangées** : candidatures reçues aux appels publics, demandes de mise en relation envoyées, missions suivies |
| Feedbacks, Messagerie, Assistance, Mes signalements | Outils |

Le pourvoyeur ne sait pas où trouver la réponse à « qui a candidaté ? », « où en est ma demande ? » ou « où en est ma mission ? ». Le menu reflète une vue par modèle, pas ses questions.

## Le parcours que le menu doit suivre

```
Trouver un consultant → mise en relation (accord, coordonnées)
                      → invitation à un appel à mission → mission en cours → retour d'expérience
Appel à mission publié → candidatures → invitation acceptée → mission
```

## Menu cible

```
Tableau de bord
── Besoin ──
Appels à mission        (+ pastille : nouvelles candidatures)
Trouver un consultant   (onglets : Annuaire | Mes mises en relation)
── Suivi ──
Invitations             (+ pastille : réponses reçues)
Missions                (en cours et terminées)
Retours d'expérience    (+ pastille : à donner)
── Échanges ──
Messagerie              (+ pastille : non lus)
── Aide ──
Assistance
Mes signalements
```

| Entrée | Réponse à | Contenu |
|---|---|---|
| **Appels à mission** | « J'ai un besoin » | Publication et clôture. La fiche de chaque appel porte ses candidatures, ses documents et les consultants invités. |
| **Trouver un consultant** | « Je cherche quelqu'un » | Annuaire, et un onglet **Mes mises en relation** : demandes envoyées et leur état (en attente du consultant, acceptée, refusée, accès retiré). Une demande acceptée affiche « Écrire » et les coordonnées partagées. |
| **Invitations** | « J'ai invité » | Invitations envoyées à un consultant pour un appel, avec leur état. Se crée depuis la fiche d'un appel ou d'un consultant. |
| **Missions** | « Ça avance » | Missions confirmées, en cours ou terminées : documents, relances, clôture. |
| **Retours d'expérience** | « Ma mission est finie » | Historique et retours à donner. |

Les **candidatures** ne forment pas une entrée : elles se lisent dans la fiche de l'appel concerné, avec un compteur dans la liste.

## Tableau de bord

Orienté actions. Quatre blocs, chacun avec son lien : appels ouverts et nouvelles candidatures; réponses reçues (invitations, mises en relation); missions en cours à suivre ou à clôturer; retours à donner. Un bloc vide propose l'action suivante (« Publier un appel à mission », « Trouver un consultant »).

## Principes de page

- Le titre d'une page est le libellé du menu. Plus de « Suivi des missions et des invitations ».
- Une page = un tableau ou une liste. Pas de tableaux empilés (charte des pages à venir).
- Les statuts s'écrivent en français courant (« En attente du consultant »), pas en majuscules techniques (« EN ATTENTE », « SANS SUITE »).
- Les mots « collaboration » et « demande de contact » disparaissent de l'écran (voir vocabulaire).

## User stories

- En tant que pourvoyeur, je publie un appel à mission et je vois sur sa fiche qui a candidaté.
- En tant que pourvoyeur, j'invite un consultant depuis la fiche d'un appel et je vois si l'invitation est acceptée.
- En tant que pourvoyeur, je retrouve toutes mes mises en relation et leur état au même endroit que l'annuaire.
- En tant que pourvoyeur, une pastille m'indique quand une réponse ou une candidature arrive.
- En tant que pourvoyeur, je clôture une mission et je donne mon retour depuis la même page.
- En tant que pourvoyeur, je n'ai jamais deux entrées de menu qui semblent faire la même chose.

## Décisions prises

1. **Quatre objets, quatre endroits** : appel à mission, mise en relation, invitation, mission. La page « Missions et invitations » disparaît.
2. **Les mises en relation vivent dans « Trouver un consultant »** (onglet), car elles prolongent la recherche.
3. **« Retours d'expérience » reste une entrée de menu, avec pastille.** Si le menu devient trop chargé, c'est la première entrée à retirer, en gardant le bloc du tableau de bord.
4. **Libellé « Appels à mission »** dans l'espace, comme sur le site public. Le mot « mission » ne désigne que la collaboration confirmée.
5. **Pourvoyeur restreint ou suspendu : toutes les entrées restent visibles en lecture seule.** Seuls les boutons d'action (publier, inviter, demander, écrire) sont désactivés, avec la raison affichée. L'assistance reste ouverte.
