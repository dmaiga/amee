# Audit UI — site public AMEE

Date : 2026-12-04
Statut : **clos pour les corrections UI identifiées dans le site vitrine** (2026-12-04).
Périmètre : `web_public/templates/` et `web_public/static/web_public/css/amee.css`.
Méthode : revue du code et des gabarits. Le rendu réel sur mobile et bureau reste à vérifier dans un navigateur.

## Constat

La perception d'une interface trop grasse et difficile à lire est cohérente avec les règles visibles dans le code :

| Point | Éléments observés | Effet probable |
|---|---|---|
| Graisse trop présente | Grands titres, titres de cartes, navigation, sous-menus, boutons et libellés utilisent souvent `font-weight: 600` ; chiffres et certains repères utilisent 700. | La graisse distingue moins bien les informations prioritaires. |
| Texte secondaire petit | `.caption` : 12 px ; `.body-sm`, `.stat__label` et plusieurs libellés : 14 px ; `.step__desc` et les sous-titres de menu : 13 px. | Lecture plus exigeante, notamment sur mobile. |
| Hiérarchie irrégulière | Plusieurs familles de titres (`.display-xl`, `.display-lg`, `.h1` à `.h3`, `.news__title`, `.objective__statement`) et repères en capitales espacées (`.eyebrow`). | Les pages peuvent manquer d'un rythme institutionnel cohérent. |
| Densité de composants | Les pages d'adhésion et de roster utilisent de nombreux labels, badges et cartes autour du contenu. | La priorité du message et le parcours de lecture peuvent devenir moins clairs. |

Ces observations portent sur les styles et les gabarits. Elles ne constituent ni une mesure de contraste ni une validation d'accessibilité. Le rendu des polices, les retours à la ligne et les états interactifs demandent une vérification visuelle.

## Recommandations

1. Définir quatre niveaux typographiques stables : titre de page, titre de section, titre de carte et texte courant. Réserver la graisse forte aux titres majeurs et à quelques actions ; utiliser 400 ou 500 pour les libellés, liens et navigation courante.
2. Donner au texte informatif une taille et un interlignage confortables sur mobile comme sur bureau. Éviter 12 px pour une information utile et maîtriser la largeur des lignes dans les articles, la FAQ et les pages de présentation.
3. Réduire les capitales espacées et les badges décoratifs. Utiliser la structure et les espacements pour guider la lecture ; faire ressortir une action principale par zone.
4. Harmoniser l'accueil, l'association, les publications, le roster, l'adhésion et le contact sur une même grille de titres, de marges et de liens. Vérifier les contrastes et les états clavier à deux largeurs représentatives.

## Effort estimé

| Étape | Livrable | Effort |
|---|---|---:|
| Revue visuelle et cadrage | Captures des pages représentatives à deux largeurs, relevé des contrastes et hiérarchie cible | 1–2 JP |
| Système typographique | Ajustement des jetons et composants CSS, états des liens et boutons | 2–3 JP |
| Harmonisation des pages | Reprise des gabarits et du rythme éditorial sur les parcours publics prioritaires | 2–4 JP |
| Recette | Vérification mobile/bureau, clavier, contenus longs et corrections | 1–2 JP |
| **Total UI** | | **6–11 JP** |

Cette estimation couvre le site public. Les espaces membres et le backoffice demandent un audit et un chiffrage distincts.

## Suivi du 2026-12-04

La reprise du site vitrine a été appliquée dans `amee.css`, `base_site.html` et la page du roster : police Public Sans unifiée, titres et chiffres moins massifs, navigation et libellés allégés, textes secondaires agrandis, lignes de lecture mieux limitées, liens textuels soulignés, bandeaux intérieurs simplifiés et introduction du roster raccourcie. Les règles sont décrites dans [la charte graphique](../charte-ui/charte-graphique-site-public.md).

Vérification technique : `manage.py check` sans erreur et 72 tests de `web_public/tests.py` réussis avec une base SQLite temporaire. La revue visuelle sur navigateur reste à faire ; le serveur local n'a pas pu être démarré dans l'environnement d'exécution (`Operation not permitted`).

**Décision complémentaire du 2026-12-04 :** la page Roster et ses fiches ont été retirées de la vitrine. Les visiteurs ne peuvent plus les consulter ; les pourvoyeurs utilisent leur espace dédié. Le constat initial sur la densité de la page Roster est conservé comme historique.

## Clôture du périmètre UI (2026-12-04)

Les corrections prévues dans cet audit sont appliquées : hiérarchie typographique et lisibilité, navigation allégée, bandeaux quadrillés uniformes, miniatures dans le fil d'actualité, carrousels pleine largeur pour les autres albums et les articles liés, filtres d'actualité défilables horizontalement sur mobile et extraits « à la une » ramenés à 24 mots. La [charte graphique](../charte-ui/charte-graphique-site-public.md) décrit le système utilisé.

Contrôles réalisés : `manage.py check` sans erreur, syntaxe du script de carrousel valide et **74 tests du site public réussis** avec une base SQLite temporaire. Le présent audit de corrections est clos. Le rendu mobile et bureau n'a pas pu être inspecté dans un navigateur depuis cet environnement ; cette vérification visuelle reste à faire avant de qualifier la qualité finale du site ou d'autoriser sa mise en production.
