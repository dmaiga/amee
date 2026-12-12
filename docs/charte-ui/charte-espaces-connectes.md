# Charte UI — espaces connectés AMEE

Date : 2026-12-06  
Statut : **appliquée** aux espaces pourvoyeur, consultant et gestion (système de composants en bas de page ; quelques pages de gestion restent à l'ancien style, voir TODO.md).  
Périmètre : espace membre/consultant, espace pourvoyeur d'emploi/client et backoffice.

Cette charte s'inspire de la [charte du site public](charte-graphique-site-public.md) pour garder une identité AMEE cohérente, tout en tenant compte du travail quotidien dans les espaces connectés : consulter des dossiers, effectuer des actions, suivre des statuts et traiter des formulaires.

Les principes ci-dessous sont mis en œuvre par le système de composants décrit en fin de document (`theme/static_src/css/espace.css`, conteneur `.ds`). Les mentions de CDN et de thèmes multiples dans les sections 1 à 8 décrivent l'état d'avant la refonte : Tailwind et daisyUI sont maintenant compilés localement.

**Décisions actées :** Public Sans sera auto-hébergée dans le projet et les couleurs/jetons de la charte publique seront réutilisés autant que possible. Les ressources UI nécessaires (CSS, polices, icônes et bibliothèques retenues) seront compilées ou préparées en statique, servies localement par Django et suivies dans GitHub avec leurs sources et leur méthode de génération. L'interface ne dépendra pas d'un CDN ni d'un thème distant au chargement. Le choix final des tailles et des détails de composants restera ouvert jusqu'à la revue visuelle.

## 1. Principes d'interface

- **Faire comprendre la prochaine action.** Chaque écran présente un titre précis, un court contexte si nécessaire, puis l'action principale.
- **Garder des repères communs.** Même vocabulaire, même hiérarchie visuelle, mêmes états et mêmes contrôles dans les trois espaces.
- **Montrer ce qui est utile au rôle.** La navigation et les actions disponibles suivent les droits réels; masquer un lien ne remplace jamais le contrôle d'accès côté serveur.
- **Rendre les dossiers lisibles.** Distinguer les informations de référence, le statut courant, l'historique et les actions possibles.
- **Éviter l'encombrement.** Une action principale par zone; les actions secondaires restent visibles sans rivaliser avec elle.

## 2. Identité visuelle partagée

Réutiliser les jetons définis dans la [charte du site public](charte-graphique-site-public.md) : fonds doux, surfaces blanches, texte sombre, verts AMEE pour les actions et liens, accent chaud en usage ponctuel. Les couleurs portent un sens constant dans toutes les interfaces. Les couleurs d'état restent accompagnées d'un libellé ou d'une icône compréhensible.

| Rôle visuel | Référence | Usage dans les espaces connectés |
|---|---|---|
| Fond général | `--bg` de la charte publique | Fond de page, sans réduire le contraste du contenu |
| Surface | `--surface` | Panneaux, formulaires, tableaux et menus |
| Texte | `--ink` et `--ink-muted` | Contenu principal et informations secondaires lisibles |
| Action / lien | `--brand` et `--brand-text` | Action principale et liens identifiables |
| Accent | `--accent` | Repère ponctuel, jamais seul indicateur d'un état |
| États | succès, attention, erreur, information | État réel présenté avec du texte explicite |

Éviter d'introduire des couleurs propres à chaque portail. Les fonds de navigation et les surfaces peuvent varier légèrement pour identifier la zone, sans créer une nouvelle palette ni dégrader la cohérence.

## 3. Typographie et lecture

Reprendre **Public Sans**, auto-hébergée, et les tailles confortables de la charte publique. Éviter une police chargée depuis un CDN. Garder le texte courant à 16 px ou plus lorsque possible, les aides à une taille lisible, et limiter la largeur des paragraphes longs.

| Niveau | Usage |
|---|---|
| Titre de page (`h1`) | Nom de la tâche ou du dossier, un seul par écran |
| Titre de section (`h2`) | Regrouper les informations d'un même sujet |
| Titre de panneau (`h3`) | Identifier une carte, une étape ou un bloc de formulaire |
| Texte courant | Instructions, explications, données descriptives |
| Métadonnée | Date, référence ou information secondaire; ne jamais y placer seule une consigne indispensable |

Utiliser les graisses 400 et 500 pour le texte et les contrôles; réserver 600 aux titres et au repère de navigation actif. Les capitales et les petits libellés espacés restent ponctuels.

## 4. Structure des espaces

### Navigation

- Conserver une navigation latérale sur ordinateur et un panneau ouvrable sur mobile.
- Afficher les libellés en toutes lettres, avec une icône d'appui cohérente; l'icône seule ne porte pas le sens.
- Distinguer clairement la page active et garder un focus clavier visible.
- Regrouper les entrées par tâche avec des intitulés simples.
- Afficher les compteurs uniquement pour des éléments qui attendent réellement une action; ne pas utiliser un compteur comme décoration.
- Placer le profil, les réglages personnels et la déconnexion dans une zone stable.

### En-tête et contenu

- L'en-tête identifie la page et garde les notifications et le compte accessibles.
- Le contenu commence par le titre, puis les explications nécessaires, puis l'action principale ou les priorités.
- Utiliser une largeur de lecture adaptée : plus large pour les tableaux, plus étroite pour les formulaires et les textes longs.
- Sur mobile, empiler les blocs, préserver l'ordre de lecture et éviter le défilement horizontal de la page. Les tableaux larges peuvent défiler dans leur propre conteneur.

### Tableau de bord

Présenter les tâches à traiter avant les indicateurs généraux. Chaque indicateur a un libellé, une période ou un contexte si nécessaire, et mène vers la liste correspondante. Limiter le nombre de cartes et ne pas faire reposer la compréhension sur un graphique seul.

## 5. Composants communs

| Composant | Règle d'usage |
|---|---|
| Bouton principal | Une action dominante par écran ou groupe; libellé avec un verbe concret |
| Bouton secondaire | Action utile mais non prioritaire, visuellement plus discrète |
| Action destructive | Style d'alerte, confirmation lorsqu'elle est difficile à annuler, explication de l'effet |
| Carte | Un sujet, titre explicite, statut si utile, contenu et action dans cet ordre |
| Badge de statut | Vocabulaire simple et stable; texte toujours visible, couleur en renfort |
| Tableau / liste | Colonnes utiles, en-têtes explicites, actions regroupées et accessibles sur petit écran |
| Fil d'activité | Événements datés dans l'ordre, avec auteur ou origine quand disponible |
| Notification | Message bref indiquant le résultat et, si nécessaire, l'étape suivante |
| État vide | Expliquer pourquoi la liste est vide et proposer l'action pertinente selon le rôle |
| Boîte de dialogue | Réservée à une décision courte; les parcours et formulaires longs ont leur propre page |
| Liste recherchable | Toute sélection d'une entité qui existe en liste (consultant, appel à mission, secteur, zone, organisation, membre) est un `<select class="js-searchable">` (`theme/static_src/js/searchable_select.js`, recherche en haut de la liste ; le select natif reste utilisable sans JavaScript). Les choix courts d'état ou de catégorie restent des selects natifs |
| Bouton « Écrire » | Composant unique `{% bouton_ecrire personne %}` : « Écrire » si l'échange est permis, « Demander une mise en relation » quand un lien est fourni, désactivé avec la raison si le compte est restreint, absent sinon |
| Actions groupées | Case par ligne, case « tout cocher », action choisie en tête de tableau, confirmation avant d'appliquer, résultat affiché ; la ligne de l'utilisateur lui-même est exclue |

## 6. Formulaires et dossiers

- Placer un libellé visible au-dessus de chaque champ; ne pas utiliser le placeholder comme seul libellé.
- Regrouper les champs par sujet et garder les explications près du champ concerné.
- **Filtres et recherches** : un champ texte `q` sert à chercher librement dans du texte, jamais à retrouver par son nom une entité que l'on peut lister (utiliser la liste recherchable). Chaque filtre a un libellé visible au-dessus ; la barre de filtres propose « Afficher les résultats » et « Réinitialiser ».
- Indiquer clairement les champs requis et expliquer les erreurs en texte, à proximité du champ et dans un résumé si le formulaire est long.
- Préserver les valeurs déjà saisies après une erreur lorsque c'est possible.
- Pour les dossiers à étapes, montrer l'étape courante, les pièces attendues, le statut et la prochaine action.
- Demander une confirmation avant une action qui change un statut important, puis afficher le résultat.
- Garder les commandes principales accessibles sur téléphone sans qu'elles couvrent les champs.

## 7. Accessibilité et adaptation

- Utiliser les éléments HTML selon leur fonction, une structure de titres ordonnée et des libellés explicites.
- Rendre toutes les actions utilisables au clavier; le focus doit être visible et ne pas être masqué par un panneau.
- Maintenir un contraste vérifiable entre texte, fond, bordures de champs et états interactifs.
- Associer les messages d'erreur aux champs concernés et annoncer les retours de formulaire aux technologies d'assistance.
- Respecter le zoom du navigateur et la préférence de réduction des animations.
- Vérifier les parcours essentiels sur téléphone et ordinateur, avec clavier et contenus réels, dont les états vides, erreurs, chargement et succès.

## 8. Application et vérification

Avant la reprise des interfaces, définir les jetons et composants partagés une seule fois. Les espaces membre/consultant, client et backoffice les consomment; leurs différences de rôle restent portées par les contenus et les actions autorisées, pas par trois styles divergents. Garder dans le dépôt les fichiers sources, la configuration de compilation et les fichiers statiques produits nécessaires à l'application. Les dépendances doivent pouvoir être installées et compilées à nouveau à partir de versions documentées.

La revue visuelle devra couvrir au minimum : connexion et récupération d'accès; tableau de bord membre; candidature et activité consultant; tableau de bord client, création de mission, candidatures et recherche; tableau de bord backoffice, listes et formulaires; affichage des droits selon BUREAU, COMPTA et SUPERADMIN. La validation finale se fait sur mobile et ordinateur après intégration.

## Décisions actées et point encore ouvert

- **Acté — ressources locales :** auto-héberger Public Sans et servir localement les ressources UI compilées/préparées, avec les sources et la configuration suivies dans GitHub.
- **Acté — cohérence visuelle :** réutiliser autant que possible les couleurs et jetons de marque du site public, avec des composants adaptés aux tâches internes.
- **Ouvert jusqu'à la preuve visuelle :** valider les tailles, les états, la navigation latérale et les règles de formulaire après examen des écrans sur téléphone et ordinateur.

Voir aussi la [charte du site public](charte-graphique-site-public.md).

## Système de composants des espaces connectés (2026-12-12)

Issu des maquettes de Claude Design (temps 1 et 2), implémenté d'abord dans l'**espace pourvoyeur**. Il remplace, pour les pages migrées, le crème et les composants `amee-*` par un fond neutre et un jeu de composants commun.

- **Où est le code.** Jetons et composants : [theme/static_src/css/espace.css](../../theme/static_src/css/espace.css), limités au conteneur `.ds` (classe du `<body>` des gabarits migrés). Gabarit de base : `portals/templates/base_pourvoyeur.html`. Scripts : `menu_actions.js` (menu « Actions » complet au clavier) et `searchable_select.js` (liste déroulante recherchable, motif combobox), dans `theme/static_src/js/`. Aides de liste : `portals/listes.py` et `portals/templates/ui/_barre_resultats.html`.
- **Fonds.** `bg-page` `#F5F7F8` (page), `bg-card` blanc (ce qu'on lit), `bg-inset` `#EDF1F2` (en retrait, survol), `bg-selected` `#E8F3E8` (choisi). Plus aucun fond crème ; `base-200` et `base-300` du thème daisyUI suivent.
- **Couleur.** Le vert dit « agir » ; l'accent `#B04A1E` dit « Recommandé par l'AMEE » et rien d'autre ; l'état n'est jamais porté par la couleur seule (toujours un mot dans un badge).
- **Pastille de compteur.** Une seule couleur (vert profond) : « cela attend ma décision ». Appels à mission (candidatures à examiner), Invitations (réponses non consultées), Messagerie (non lus), rien d'autre.
- **Mesures.** Entrée de barre latérale 36 px (44 px au toucher), ligne de tableau 56 px (48 px sur une ligne), texte 16 px pour les phrases et champs, 15 px pour l'interface dense, 14 px au plus bas.
- **Page de travail.** Chaque page de liste suit : titre et but en une phrase, bouton principal, raccourci « À traiter (n) » seulement s'il y a une file, zone de filtres (libellé au-dessus, « Afficher les résultats » et « Réinitialiser »), ligne de résultat (nombre, filtres actifs retirables, tri), tableau (cartes sur téléphone), états vides à trois cas (jamais rien eu, filtres trop stricts, rien à traiter). Les filtres vivent dans l'adresse de la page, sans recherche en direct.
- **Une action visible par ligne**, le reste dans un menu « Actions » avec libellé.
- **Noms à ne pas reprendre de daisyUI** : le menu s'appelle `.act-menu` (et non `.menu`) et la pile verticale `.vstack` (et non `.stack`, qui estompe ses enfants).
- **Barre latérale réduite** : choix mémorisé dans le navigateur (`localStorage`).
- **Formulaires.** Dans une page `.ds`, un champ s'écrit `{% load ds_forms %}{% champ form.titre large=True recherche=True aide="…" %}` (bloc `.field` : libellé, marque « obligatoire », classes `input` ou `select`, aide et erreur reliées par `aria-describedby`) ; `{% resume_erreurs form "Titre du résumé" %}` écrit le résumé d'erreurs avec un lien par champ. Les formulaires utilisés ailleurs (site public, gestion) gardent le rendu `amee-champ`. Les étapes d'un formulaire long : `.stepper` et `.recap`.
- **Mise en page.** Le contenu d'une page est centré dans la zone principale (`.page` a `margin-inline:auto`), jamais collé à la barre latérale. La colonne d'actions d'un tableau a une largeur automatique (un `width:1%` faisait déborder deux boutons côte à côte).
- **Fenêtre modale.** `<dialog class="dialog">` avec `.dialog__head`, `.dialog__body`, `.dialog__foot` ; un bouton `data-dialog-open="id"` l'ouvre, `data-dialog-close` la ferme (`theme/static_src/js/dialogue.js`). Réservée à une décision courte : l'invitation à un appel et la demande de mise en relation sur la fiche d'un consultant.
- **Liste recherchable.** À l'ouverture, le champ est vide (la valeur choisie reste visible en indication) : on tape tout de suite sans rien effacer.
- **Ne pas montrer ce que la personne ne peut pas voir.** Aucune carte ni phrase qui décrit des informations réservées à d'autres (par exemple le dossier d'un consultant).
- **Contenus (actualités, ressources, opportunités).** Cartes seulement (pas de vue liste), `.cards` + `.card-item` : toute la carte est cliquable par le lien du titre, une mention « Lire » discrète en pied. Aucun compteur de lectures, de vues ou de téléchargements dans les espaces connectés. Chaque contenu a sa page de détail, et le retour mène à la liste, jamais au tableau de bord ; une ressource se télécharge depuis sa page de détail, après lecture de sa description.
- **Carte consultant (annuaire).** Pour décider d'en savoir plus : nom, disponibilité, recommandation, titre, niveau, ancienneté, langues, secteurs. Pas d'action secondaire ; la carte ouvre la fiche, « Inviter » ouvre la fiche avec la fenêtre d'invitation.
- **Pagination.** 25 lignes par page : `portals.listes.pagine(request, liste)` ou `paginate_by = 25`, puis `{% include "ui/_pagination.html" %}` ; le nombre affiché dans la ligne de résultat est `page_obj.paginator.count`, jamais la taille de la page.
- **Espace consultant.** `base_espace.html` est le cadre du membre-consultant ; son menu suit la situation de la personne (candidat, membre, candidat au roster, consultant) et la surbrillance vient de `portals.context_processors.menu_membre`. Les pages partagées avec la gestion (assistance, signalements, messagerie) s'enveloppent dans `<div class="ds">` pour garder les composants sous n'importe quel cadre.
- **Espace gestion.** `backoffice/base.html` (`<body class="ds ds-compat">`) : barre latérale à groupes, menu limité par rôle (`_MENU_GESTION`). Les pages non migrées s'affichent dans ce cadre grâce à la couche `.ds-compat` (boutons, espacements), qui disparaîtra avec elles. Les onglets de langue des anciens formulaires (radios daisyUI) sont rendus par `.ds .tabs:has(> input.tab)`.
- **Décisions en modale.** Accepter, refuser, suspendre, affecter, statuer : une modale avec motif obligatoire quand la décision est négative ; l'utilisateur connecté et la date du jour sont enregistrés pour l'audit, on ne les saisit pas.
- **Formulaire en plusieurs étapes.** `theme/static_src/js/assistant.js` : `<form data-assistant>`, sections `data-etape`, dernière section `data-recap` ; contrôle chaque étape, récapitulatif avec « Modifier », ouvre l'étape du premier champ en erreur.
- **Champ facultatif.** `{% champ form.x facultatif=True %}` écrit « (facultatif) » ; on indique le facultatif plutôt que l'obligatoire sur les formulaires de saisie courante.
- **Pièce jointe.** Composant `tickets/_joindre.html` : bouton « Joindre un fichier » avec le nom du fichier choisi à côté.
- **Reste à faire** : logo officiel (carré « A » provisoire) ; pages de gestion restantes (voir TODO.md).
