# Conception : contenus et publication (backoffice)

**État : livré (lot 20), voir [lots livrés](../archive/lots-livres.md).** Écarts avec le texte ci-dessous : la famille **Vidéo** s'ajoute aux quatre familles ; la page est un gabarit unique avec onglets ; la publication programmée est une règle commune (publié + date). Concerne l'équipe de gestion (rôle BUREAU, voir [identite-visibilite-acces.md](identite-visibilite-acces.md)). L'apparence des listes et des cartes relève de la charte des pages (document à venir).

## Constat (état du code)

Le menu a une seule entrée, « Contenus et publications », qui ouvre un tableau de bord « Pilotage CMS » avec des compteurs et des tableaux des derniers éléments. Il existe quatre familles de contenu, chacune avec sa liste et son propre bouton « Créer » :

| Famille | Modèle | Types ou catégories | Audience |
|---|---|---|---|
| Articles | `Article` | 10 types : actualité, événement, communiqué, opportunité, formation, partenariat, appel, webinaire, campagne, autre | Public |
| Opportunités | `Opportunity` | emploi, stage, appel d'offre, collaboration | Membres ou public |
| Ressources | `Resource` | guide, rapport, texte réglementaire, étude de cas | Membres ou public |
| Galeries | `Gallery` | activités, avec photos | Public |

Problèmes relevés :
- **Aucun point de départ commun** : pour créer, il faut d'abord savoir dans quelle famille aller.
- **Doublon de types** : un article peut être de type « Opportunité », « Appel » ou « Partenariat » alors que les opportunités ont leur propre famille. Le même contenu peut donc être créé de deux façons.
- **Libellés incohérents** d'une liste à l'autre : « Voir / Edit », « Voir / Editer », « Gérer / Supprimer ».
- **État de publication hétérogène** : booléen `publie` seul, ou `publie` plus date programmée (articles).
- **Gouvernance** (mandats, fonctions) rangée dans le même module que le contenu éditorial, avec une entrée de menu séparée.

## Principe

**On part de ce qu'on veut publier.** Un seul bouton **Nouveau** propose les familles; la liste de départ montre l'ensemble avec un état clair.

## Page « Contenus et publications »

```
Contenus et publications                         [ Nouveau ▾ ]
                                                   ├ Article
                                                   ├ Opportunité
                                                   ├ Ressource
                                                   └ Galerie
[ Articles | Opportunités | Ressources | Galeries ]     (onglets)
 Recherche · Filtre état · Filtre audience
 Liste (une carte ou ligne par contenu)
```

- Le bouton **Nouveau** (liste déroulante) est présent sur la page et sur chaque onglet. Il n'est plus remplacé par un « Créer » propre à chaque liste.
- Chaque entrée du déroulant ouvre le formulaire de la famille, **sans nouvel écran de choix**. Pour un article, le **type** se choisit comme premier champ du formulaire.
- Les compteurs actuels du tableau de bord deviennent des **raccourcis de filtre** : « 3 brouillons » ouvre la liste filtrée.
- Dans chaque onglet, les mêmes actions portent les mêmes mots : **Voir**, **Modifier**, **Supprimer**, dans le même ordre.

## État et audience, partout les mêmes

| État | Sens |
|---|---|
| Brouillon | Non visible |
| Programmé | Publication à une date future |
| Publié | Visible |

| Audience | Sens |
|---|---|
| Public | Visible sur le site public |
| Membres | Réservé aux membres connectés |

Chaque contenu affiche un badge d'état et un badge d'audience dans la liste, avec les mêmes couleurs.

## User stories

- En tant que Bureau, je clique sur **Nouveau**, je choisis ce que je veux publier, et je suis dans le bon formulaire.
- En tant que Bureau, je vois d'un coup d'œil ce qui est publié, programmé ou en brouillon.
- En tant que Bureau, je retrouve un contenu par son titre sans savoir dans quelle famille il est.
- En tant que Bureau, je prévisualise un contenu avant de le publier.
- En tant que Bureau, je sais si un contenu est public ou réservé aux membres sans ouvrir le formulaire.

## Décisions prises

1. **Quatre entrées dans « Nouveau »** (Article, Opportunité, Ressource, Galerie), pas une entrée par type d'article : un menu de dix-sept lignes serait pire que le problème. Le type d'article reste un champ du formulaire.
2. **Retirer « Opportunité », « Appel » et « Partenariat » des types d'article à la création.** Ces contenus se créent dans la famille Opportunités. Les articles existants de ces types restent affichés tels quels, sans migration de données.
3. **Onglets par famille plutôt qu'une liste fusionnée.** Une liste fusionnée demanderait un modèle commun ou une requête composite pour un gain faible, alors que le Bureau sait en général ce qu'il cherche. Une **recherche transversale** sur le titre dans la page d'accueil du module compense.
4. **Même vocabulaire d'état et d'audience** sur les quatre familles. Le programme de publication, aujourd'hui propre aux articles, est étendu aux opportunités et aux ressources dans un second temps.
5. **Mandats et fonctions du Bureau** gardent leur entrée « Gouvernance », hors de « Contenus et publications ». Ce n'est pas du contenu éditorial.
6. **Aperçu avant publication** sur les articles et opportunités (rendu tel que le verra le public).

7. **Galeries : état actuel conservé.** On crée la galerie, puis on ajoute les photos.
8. **La newsletter est hors de ce module.** Elle garde sa propre entrée de menu et n'est pas un contenu éditorial.
9. **Pas de relecture avant publication.** Tout BUREAU publie directement, y compris les communiqués officiels.
