# Charte graphique et système de design du site public AMEE

Date : 2026-12-04
Périmètre : site vitrine et parcours publics qui utilisent `web_public/templates/base_site.html` et `web_public/static/web_public/css/amee.css`. Les espaces membres et le backoffice ont leurs propres gabarits.

## Intention

Le site présente une association professionnelle. La mise en page doit faciliter la lecture des informations, inspirer confiance et garder une hiérarchie constante d'une page à l'autre. Le contenu prime sur les effets décoratifs. Une seule action principale apparaît dans chaque zone.

La feuille `amee.css` est la **source de vérité technique** pour les valeurs et les composants. Ce document explique comment les employer ; toute modification des deux doit rester synchronisée.

## Identité visuelle

| Usage | Jeton CSS | Valeur | Règle |
|---|---|---|---|
| Fond général | `--bg` | `#F7F8F4` | Fond doux derrière les sections |
| Surface | `--surface` | `#FFFFFF` | Cartes, champs et en-tête |
| Texte principal | `--ink` | `#1C2923` | Titres et texte courant |
| Texte secondaire | `--ink-muted` | `#4A5A50` | Métadonnées et aides, sans affaiblir une information indispensable |
| Vert d'action | `--brand` | `#297F29` | Bouton principal et repère d'état |
| Vert de lien | `--brand-text` | `#1E6A1F` | Liens sur fond clair |
| Vert profond | `--brand-deep` | `#174D3A` | Bandeaux et pied de page |
| Accent | `--accent` | `#B04A1E` | Usage ponctuel, jamais une seconde action principale |

Conserver le logo et ses proportions. Ne pas ajouter de couleur pour un nouveau composant lorsque les jetons existants couvrent son rôle. Les couleurs d'état (`success`, `warning`, `danger`, `info`) servent à communiquer un état réel et sont accompagnées d'un texte explicite.

## Typographie

La police du site est **Public Sans**, auto hébergée, avec les polices système en repli. Une même famille sert aux titres, au texte courant, aux chiffres et à la navigation. Les titres sont en casse normale ; les repères `.eyebrow` ne sont plus forcés en capitales.

| Niveau | Classe | Taille bureau | Graisse | Usage |
|---|---|---:|---:|---|
| Titre de page | `.display-xl` | Fluide, jusqu'à 52 px | 600 | Un seul `h1` par page |
| Titre de section | `.display-lg` | Fluide, jusqu'à 36 px | 600 | Sections principales |
| Titre intermédiaire | `.h1`, `.h2` | 30 / 24 px | 600 | Sous-sections et encarts majeurs |
| Titre de carte | `.h3`, `.card__title` | 19 / 22 px | 600 | Élément court, au-dessus d'un résumé régulier |
| Texte courant | `body`, `.prose` | 16 / 17 px | 400 | Paragraphes ; interligne de 1,65 à 1,75 |
| Texte mis en avant | `.body-lg` | 18 px | 400 | Introduction courte, jamais un paragraphe dense en bandeau |
| Texte secondaire | `.body-sm`, `.caption` | 15 / 14 px | 400 | Date, légende et informations complémentaires |
| Libellé et repère | `.label`, `.eyebrow` | 15 / 14 px | 500 | Catégorie, label, navigation secondaire |

Réserver la graisse 600 aux titres et à l'élément de navigation actif. Utiliser 500 pour les boutons, labels et liens ; garder les paragraphes en 400. Ne pas réduire une information utile à 12 px. Les articles et pages de présentation utilisent `.prose` pour limiter les lignes à environ 66–68 caractères.

## Mise en page et composants

- **Grille** : `.container` limite la largeur à 1200 px ; les textes longs utilisent une colonne plus étroite. Les sections respirent grâce à l'échelle `--space-1` à `--space-8` (4 à 64 px).
- **Bandeaux** : titre concis, introduction courte et, si nécessaire, une action principale. Les bandeaux des pages intérieures utilisent un fond vert uniforme quadrillé, avec des lignes discrètes de 48 px. Une image d'accueil peut être utilisée si le texte reste lisible.
- **Cartes** : titre, résumé, métadonnées et action dans cet ordre. Les badges signalent une catégorie ou un statut utile ; ils ne remplacent pas un titre.
- **Boutons** : `.btn--primary` pour l'action principale, `.btn--secondary` ou `.btn--ghost` pour les autres. La couleur et le libellé doivent expliquer l'action. Une zone de clic importante garde au moins 44 px de hauteur.
- **Liens** : dans un paragraphe, le lien doit rester identifiable sans survol. `.text-link` est souligné. Un lien de carte peut se distinguer par son cadre et son état au survol ou au focus.
- **Formulaires** : label visible au-dessus du champ, aide et erreur au plus près. Les champs gardent une police de 16 px pour rester confortables sur téléphone.
- **Navigation** : graisse 500 pour les liens, 600 uniquement pour la page active. Les sous-titres du menu restent lisibles à 14 px. Le focus clavier doit être visible.
- **Carrousel pleine largeur** : réserver `bleed-carousel` aux séries visuelles comme les autres albums et les articles liés. Le premier élément reste aligné sur la grille du contenu ; le rail s'étend jusqu'aux bords de l'écran. Les flèches ont un libellé accessible, la zone défile aussi au doigt et au clavier, et le mouvement respecte la préférence de réduction des animations.
- **Filtres d'actualité** : sur téléphone, les filtres restent sur une ligne et se parcourent horizontalement. L'extrait « à la une » est limité à 24 mots sur l'accueil et la page Publications.

## Règles éditoriales

Écrire des titres explicites et courts. Placer la proposition essentielle au début de chaque section ; reporter les précisions dans le corps de page. Éviter de cumuler plusieurs repères (« eyebrow », badge, titre, sous-titre) pour une même information. Sur les pages roster et adhésion, expliquer d'abord l'action possible pour le visiteur, puis les conditions détaillées.

## Vérification avant livraison

Examiner au minimum l'accueil, l'association, les publications (liste et article), l'adhésion et le contact sur téléphone et ordinateur. Vérifier les contenus longs, les retours à la ligne, le contraste réel, les liens, le focus clavier, le zoom du navigateur et les états de formulaire. Les changements de composants partagés doivent être vérifiés sur toutes ces pages. Le Roster est réservé à l'espace pourvoyeur depuis le 2026-12-04.

Voir aussi [l'audit UI](../audit/audit-ui-site-public.md) pour le constat initial et [l'estimation](../audit/estimation-rattrapage-et-audit-ui.md) pour le chiffrage du chantier. La [charte des espaces connectés](charte-espaces-connectes.md) reprend les repères communs pour l'espace membre/consultant, l'espace client et le backoffice.
