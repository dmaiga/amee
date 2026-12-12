# Brief pour Claude Design : design system et maquettes des profils

> À coller tel quel dans Claude Design. Le but est une **ébauche** à partir de laquelle on rebondit, pas un rendu final.
>
> **Pièces jointes** : (1) captures d'écran des écrans actuels (essentiel) ; (2) [charte-espaces-connectes.md](charte-espaces-connectes.md) ; (3) [charte-graphique-site-public.md](charte-graphique-site-public.md) pour les jetons de marque. Ces documents décrivent **l'existant, pas la cible** : si l'un d'eux contredit ce brief (notamment le fond crème et la barre latérale, section 3 ter), le brief l'emporte.

## 1. Ce qu'on demande

1. Un **design system** pour les profils de personnes : jetons (couleurs, typographie, espacements, rayons, ombres), composants avec leurs états, règles d'usage.
2. Des **maquettes** des écrans de profil listés en section 5, en version ordinateur (1280 px) et téléphone (390 px), avec les états de la section 6.
3. Pour chaque maquette, une phrase qui dit **quelle décision l'utilisateur doit pouvoir prendre en cinq secondes**.

Livrer en français. Garder le design proche du produit existant (section 3) : on affine, on ne repart pas de zéro.

## 2. Le produit

**AMEE** : Association Malienne des Évaluations Environnementales. Plateforme web (Django, pages rendues côté serveur, pas de SPA) avec un site public et trois espaces connectés :

| Espace | Qui | Ce qu'il y fait |
|---|---|---|
| **Membre / consultant** | Un membre de l'association ; un consultant est un membre dont le profil a été validé au « roster » | Gère son profil, sa visibilité, ses invitations, ses candidatures, ses missions, son réseau, sa messagerie |
| **Pourvoyeur d'emploi** | Une organisation qui cherche des consultants (mine, banque, administration, ONG) | Publie des appels à mission, cherche des consultants, les invite, suit les missions, donne un retour |
| **Gestion (backoffice)** | Le Bureau, la comptabilité, un administrateur système | Examine les adhésions et les profils, décide, suit les paiements |

Utilisateurs : bénévoles, consultants indépendants, cadres d'organisations. Souvent sur **téléphone**, parfois sur connexion lente (Mali). Lecture en **français**.

## 3. Ce qui est déjà fixé (ne pas réinventer)

- **Stack actuelle** : Tailwind 3.4 + daisyUI, thème `amee`. Icônes **Lucide**. Police **Public Sans**, auto-hébergée. Pas de CDN, pas de police distante, pas d'image décorative lourde. **Le choix de daisyUI n'est pas un dogme** : voir la section 3 bis.
- **Couleurs (thème `amee`)** :

| Rôle | Valeur |
|---|---|
| Action principale / succès | `#297F29` (texte sur fond blanc : `#1E6A1F`) |
| Vert profond (bandeaux, pied de page) | `#174D3A` |
| Accent chaud, usage ponctuel, jamais une seconde action principale | `#B04A1E` |
| Fond de page / surface / bordure | `#F7F8F4` / `#FFFFFF` / `#E5E9E6` |
| Texte / texte secondaire | `#1C2923` / `#4A5A50` |
| Information / attention / erreur | `#2563EB` / `#A15C00` / `#B42318` |

- **Typographie** : texte courant 16 px minimum ; graisses 400 et 500 pour le texte, 600 réservé aux titres et à la navigation active ; aucune information utile en 12 px.
- **Mise en page** : navigation latérale sur ordinateur, panneau ouvrable sur téléphone ; largeur de contenu confortable (formulaires étroits, tableaux larges) ; zones cliquables de 44 px minimum.
- **Accessibilité** : contraste suffisant, focus clavier visible, l'état n'est jamais porté par la couleur seule (toujours un libellé ou une icône), libellé visible au-dessus de chaque champ.
- **Règles de libellés** : pas d'emoji dans les listes, filtres ni actions ; pas de jargon technique ; verbes concrets sur les boutons.
- **Composants existants à garder ou améliorer** : bouton principal / secondaire / destructif, carte, badge de statut, tableau compact, état vide, boîte de dialogue courte, liste déroulante avec recherche, barre de filtres (libellé au-dessus, « Afficher les résultats » et « Réinitialiser »), actions groupées sur tableau.

## 3 bis. Bibliothèque de composants : ouverte au changement

Aujourd'hui on utilise daisyUI parce que c'était le plus rapide à brancher sur Tailwind et sur des pages rendues par Django. **On n'est pas fermé à changer.** On te demande de nous aider à choisir, pas de t'adapter à daisyUI.

**Références à examiner** (et à comparer entre elles) :
- **IBM Carbon Design System** : rigueur des tableaux, formulaires et états ; jetons très structurés ; Carbon propose aussi des composants hors React.
- **Ant Design** : très riche pour les écrans d'administration, de données et de formulaires denses ; pensé pour React.
- **Material Design 3** : jetons de couleur par rôle, composants et états bien documentés, mouvement ; existe en composants web.
- **shadcn/ui** : composants copiés dans le projet, Tailwind et variables CSS ; très proche de notre outillage, mais écrit pour React.
- **WCAG 2.2 (niveau AA)** : ce n'est pas un choix, c'est le **socle obligatoire** quelle que soit la bibliothèque (contraste, cible tactile 24 px minimum et 44 px visé, focus visible et non masqué, saisie sans mémoire, aide cohérente, authentification accessible).

**Contrainte technique à garder en tête** : le site est rendu **côté serveur** (Django, pas d'application monopage) et les écrans ne s'appuient que sur du HTML, du CSS Tailwind et un peu de JavaScript natif. Une bibliothèque fondée sur React ne peut donc pas être adoptée telle quelle. Elle reste utile comme **référence de design** : on peut en reprendre les jetons, la hiérarchie, les états et les motifs d'interaction, puis les réécrire en HTML et Tailwind.

**Si ces références ne conviennent pas, propose-en d'autres.** La liste n'est pas fermée. Quelques pistes adaptées à des pages rendues par un serveur, à vérifier : **Tabler** (administration en HTML et CSS, très proche de nos écrans de gestion), **GOV.UK Design System** (HTML et CSS purs, formulaires et états vides exemplaires, accessibilité de référence), **Primer** de GitHub (listes, filtres, états vides, navigation latérale), **Bootstrap 5** (JavaScript natif, très documenté), **Flowbite** ou **Preline** (composants Tailwind sans framework), **Atlassian Design System** et **Polaris** de Shopify (excellents pour filtres, tableaux et états vides, à utiliser comme références de motifs). Choisis ce qui **simplifie le plus le travail** de ceux qui devront le coder, pas ce qui est le plus à la mode.

**Ce qu'on attend de toi sur ce point** :
1. Un **tableau comparatif court** de ces cinq références pour notre cas (profils, tableaux de gestion, formulaires de dossier, lecture sur téléphone) : ce qu'on y gagne, ce qu'on y perd, effort pour les traduire en HTML rendu par Django.
2. **Une recommandation** : rester sur daisyUI en le personnalisant, ou adopter le langage de design d'une autre référence en le réécrivant sur Tailwind. Dire pourquoi, et le **coût de migration** estimé (nombre d'écrans touchés, risque).
3. Une **proposition de jetons indépendante de la bibliothèque** (variables CSS : couleurs par rôle, échelle typographique, espacements, rayons, ombres) pour que le choix de la bibliothèque reste réversible.

## 3 ter. Ce qui ne va pas dans l'interface actuelle (à corriger en priorité)

Ce sont les reproches du responsable du produit. Ils passent avant l'esthétique.

1. **La couleur de fond crème chaud (`#F7F8F4`) n'est pas comprise.** Elle ne porte aucun sens et donne un aspect jauni. Propose un fond **neutre** (gris très clair ou blanc cassé froid) et explique le rôle de chaque niveau de surface : fond de page, carte, zone en retrait, zone sélectionnée. Dis si le vert doit rester la seule couleur de marque, et où l'accent chaud `#B04A1E` est vraiment utile.
2. **La barre latérale n'est pas compacte ni bien espacée.** Les entrées sont trop hautes, l'espacement vertical est irrégulier, les groupes ne se distinguent pas. Dessine une barre latérale **compacte** : hauteur de ligne, taille d'icône, espacement entre groupes, intitulés de groupe, état actif, pastille de compteur, état réduit (icônes seules) et version téléphone.
3. **Les écrans de liste n'ont pas de vraie section de sélection, filtre et recherche.** Il faut une zone claire, en haut de chaque page de liste, pensée **page par page** : quels filtres cette page exige-t-elle pour qu'on comprenne et qu'on agisse ? Règles déjà décidées :
   - toute sélection d'une chose qui existe en liste (consultant, appel à mission, secteur, zone, organisation, membre) est une **liste déroulante avec recherche en haut** (composant `js-searchable`), jamais un champ texte ;
   - le champ texte libre sert seulement à chercher dans du texte ;
   - libellé visible au-dessus de chaque filtre ; boutons « Afficher les résultats » et « Réinitialiser » ;
   - les choix courts (état, catégorie) restent des listes simples ;
   - les filtres actifs se voient et se retirent d'un clic, avec le nombre de résultats.
   Pour chaque écran maquetté, **liste les filtres choisis et justifie-les** par la décision que la page doit permettre.
4. **Les états vides n'aident pas.** Une section vide doit dire **ce qu'elle contiendra, pourquoi elle est vide, et quoi faire** (une action ou un lien précis). Dessine l'état vide de chaque liste, jamais un simple « Aucun résultat ». Distingue : jamais rien eu (démarrer), filtres trop stricts (réinitialiser), rien à traiter (bravo, voici la suite).

## 4. Vocabulaire à respecter à l'écran

| Dire | Ne pas dire |
|---|---|
| appel à mission (le besoin publié) | « offre », « publier une mission » |
| candidature | « postulation » |
| invitation | « sollicitation » |
| mise en relation (lien accepté entre deux personnes) | « mise en contact », « demande de contact » |
| mission (seulement quand la collaboration est confirmée) | « collaboration » pour un écran de suivi |
| profil visible / profil privé | « publié », « masqué » |
| Écrire (démarrer un message) | « Contacter » |
| pourvoyeur d'emploi | « client » |

## 5. Les écrans à maquetter

1. **Fiche d'un consultant vue par un pourvoyeur** (la plus importante). Doit permettre de décider « je l'invite, je lui écris ou je demande une mise en relation ».
2. **Carte de consultant dans l'annuaire du pourvoyeur** (liste filtrable : consultant, secteur, localisation, recommandation) et sa version compacte sur téléphone.
3. **Mon profil de consultant** (vue par le consultant lui-même) : ce que les autres voient, ce qui est privé, ce qui reste à compléter, bascule visible / privé, disponibilité.
4. **Carte de consultant dans le réseau** (consultant vers consultant) : « Écrire », « Demander une mise en relation », « En relation ».
5. **Profil d'un candidat sur un appel à mission** (vu par le pourvoyeur) : dossier, pièces, décision « Retenir et inviter » / « Refuser ».
6. **Profil d'un pourvoyeur** (vu par un consultant qui reçoit une invitation) : qui est l'organisation, quel appel, accepter ou décliner.
7. **Fiche d'un profil dans la gestion** (Bureau) : dossier d'adhésion et d'évaluation, décisions, historique, notes internes.

## 6. Ce qu'un profil contient et qui le voit

Quatre niveaux de visibilité. Le design doit les rendre **évidents** sans texte explicatif lourd.

| Niveau | Contenu | Qui le voit |
|---|---|---|
| Identité de base | nom, prénom, photo, titre professionnel | les membres connectés et les pourvoyeurs connectés, sauf profil privé |
| Profil consultant | résumé, secteurs, zones, langues, expertises, ancienneté, disponibilité, mention « Recommandé par l'AMEE » | les pourvoyeurs connectés si le profil est visible |
| Coordonnées | e-mail et téléphone professionnels, LinkedIn, CV partageable | seulement **après une mise en relation que le consultant a acceptée** |
| Dossier | diplômes, justificatifs, CV d'évaluation, décisions, notes internes, sanctions | la personne et la gestion |

**États à dessiner** (chacun a un traitement visuel distinct) : visible · privé (la personne n'apparaît plus dans l'annuaire) · disponible · indisponible · recommandé par l'AMEE · en relation · demande envoyée · demande reçue · compte restreint (boutons d'action désactivés avec la raison) · candidat retenu / refusé / en attente · profil incomplet · photo absente (initiales).

**Actions** selon l'état : Écrire · Demander une mise en relation · Inviter à un appel à mission · Retenir et inviter · Refuser · Signaler un problème · Passer en profil privé / Rendre mon profil visible.

## 7. Données réalistes pour les maquettes

Utiliser ces profils, tirés du jeu de démonstration : Aminata Coulibaly, « Experte en évaluation d'impact environnemental et social », senior, 12 ans, recommandée ; Moussa Traoré, hydrogéologue, expert, 18 ans ; Kadiatou Camara, chargée d'études, junior, 3 ans ; Oumar Sidibé, audit environnemental industriel. Pourvoyeurs : Sahel Mining SA, Direction Nationale de l'Assainissement, Banque de Développement du Sahel. Appels : « Étude d'impact environnemental et social d'une mine d'or », « Plan de gestion environnementale d'un projet routier ». Secteurs : Mines, Eau, Agriculture, Énergie, Infrastructures. Zones : Bamako, Sikasso, Mopti, Kayes. Langues : français, bambara, anglais. Montants en FCFA (XOF), dates en jj/mm/aaaa.

## 8. Contraintes de livraison

- Une seule action dominante par zone ; l'action secondaire ne rivalise pas.
- Pas de dépendance à une bibliothèque qui exige une application monopage (React, Vue) ni à un CDN. Tailwind, du HTML et un peu de JavaScript natif restent la base ; daisyUI peut être remplacé si tu le recommandes (section 3 bis).
- Les maquettes doivent pouvoir se traduire en gabarits Django : blocs simples, pas d'interactions qui exigent une application monopage.
- Proposer pour chaque composant : variantes, états (normal, survol, focus, désactivé, erreur), usage, contre-exemple.
- Indiquer les points où tu as hésité, pour que je tranche.

## 9. Ce qu'on attend de la première ébauche

Un document unique, dans cet ordre : (1) principes visuels en dix lignes ; (1 bis) comparatif des références (et alternatives éventuelles) et recommandation sur la bibliothèque ; (1 ter) réponse point par point aux quatre reproches de la section 3 ter, avec la barre latérale et la zone de filtres dessinées en premier ; (2) jetons indépendants de la bibliothèque ; (3) composants du profil (en-tête, carte, badge d'état, bloc de coordonnées verrouillé puis déverrouillé, bandeau « profil privé », bloc d'actions) ; (4) les sept maquettes ; (5) les questions ouvertes.
