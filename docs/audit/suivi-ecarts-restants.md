# Écarts restant à traiter

Mis à jour le 2026-12-04. Ce fichier est la liste de travail courante. Il ne contient **que des tâches encore ouvertes**, classées par priorité. Les anciens audits décrivent l'historique et ne doivent pas être lus comme une nouvelle liste de tâches.

Sources rapprochées : [a-traiter-backend.md](a-traiter-backend.md), [decisions-ecarts-roster.md](decisions-ecarts-roster.md), [dette-technique.md](dette-technique.md), [ecarts-cdc-roster.md](ecarts-cdc-roster.md), [ecarts-docs-code.md](ecarts-docs-code.md), puis les suivis plus récents de [registre-risques.md](registre-risques.md). Quand un ancien constat contredit un suivi récent ou une décision ultérieure, c'est la décision et le suivi récents qui déterminent la tâche restante.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge, levée de suspension, rappels, newsletter) et effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P2 — Référencement du site public

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| robots.txt | Servir un `robots.txt` qui autorise le site public et exclut le backoffice, les espaces connectés, l'administration et `/media/` privé, et qui indique l'adresse du sitemap. | **Tu valides ce qui est indexable.** Aucune page privée n'est explorable. |
| Sitemap | Générer un `sitemap.xml` (pages fixes, articles publiés, galeries publiées) avec `django.contrib.sitemaps`. Les brouillons n'y figurent pas. | Le sitemap ne liste que du contenu public et publié. |
| SEO | Pour chaque page publique : titre et description propres, balises Open Graph (partage), URL canonique, `lang` et alternance FR/EN (`hreflang`), données structurées de l'organisation. | **Tu valides les textes de description.** Chaque page publique a un titre et une description uniques. |

## P4 — Refonte UX et design system (backoffice, espaces connectés, site public)

Constat : le backoffice a été construit fonction Django par fonction Django, sans réflexion sur le travail réel des utilisateurs. Il en résulte une navigation à plat, des écrans chargés et des composants recréés à chaque page. La reprise se fait **dans l'ordre ci-dessous**, chaque étape étant validée par toi avant la suivante.

| Ordre | Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|---|
| 1 | Parcours utilisateurs | Lister, par rôle (SUPERADMIN, BUREAU, COMPTA, membre, pourvoyeur d'emploi), les tâches fréquentes et leur enchaînement réel (par exemple : traiter une adhésion, publier un contenu, suivre une cotisation) avant de toucher à l'interface. | **Tu valides les parcours** et les tâches à rendre rapides. |
| 2 | Navigation | Réorganiser la barre latérale du backoffice en hiérarchie par métier (groupes et sous-menus visibles selon le rôle) au lieu d'une liste d'écrans par fonction. | **Tu valides l'arborescence.** Chaque tâche fréquente est à deux clics au plus. |
| 3 | Charte et design system commun | Définir une seule charte (couleurs, typographie, espacements, boutons, formulaires, tableaux, messages, états vides) et une bibliothèque de composants de gabarits Django partagés par les **trois interfaces** : site public, espaces connectés, backoffice. Plus de composant recréé page par page. | **Tu valides la charte.** Un composant n'existe qu'une fois et les trois interfaces l'utilisent. |
| 4 | Reprise des écrans | Migrer les écrans vers les composants communs, en commençant par les parcours les plus fréquents, puis revue visuelle sur mobile et bureau. | **Tu valides le rendu.** Comportement inchangé, tests verts. |
| 5 | R12 | Découper les vues volumineuses et retirer le code mort en même temps que la reprise des écrans, avec Ruff comme garde-fou (voir ligne suivante). Pour repérer les fonctions et routes jamais appelées, passer une fois `vulture` en audit ponctuel (non bloquant : beaucoup de faux positifs avec Django), puis vérifier chaque cas à la main. | Comportement inchangé, imports et routes inutiles supprimés. |
| 6 | Ruff | Ajouter Ruff avec un jeu de règles modéré (erreurs, imports et variables inutilisés, tri des imports), migrations exclues. Corriger d'abord les avertissements sans reformater tout le code. | **Tu valides le jeu de règles.** `ruff check` passe sans erreur et tourne avant chaque commit. |
