# Écarts restant à traiter

Mis à jour le 2026-12-06. Ce fichier est la liste de travail courante. Il ne contient **que des tâches encore ouvertes**, classées par priorité. Les anciens audits décrivent l'historique et ne doivent pas être lus comme une nouvelle liste de tâches.

Sources rapprochées : [a-traiter-backend.md](a-traiter-backend.md), [decisions-ecarts-roster.md](decisions-ecarts-roster.md), [dette-technique.md](dette-technique.md), [ecarts-cdc-roster.md](ecarts-cdc-roster.md), [ecarts-docs-code.md](ecarts-docs-code.md), puis les suivis plus récents de [registre-risques.md](registre-risques.md). Quand un ancien constat contredit un suivi récent ou une décision ultérieure, c'est la décision et le suivi récents qui déterminent la tâche restante.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge, levée de suspension, rappels, newsletter) et effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P4 — Refonte UX et design system (backoffice, espaces connectés, site public)

Constat : le backoffice a été construit fonction Django par fonction Django, sans réflexion sur le travail réel des utilisateurs. Il en résulte une navigation à plat, des écrans chargés et des composants recréés à chaque page. La reprise se fait **dans l'ordre ci-dessous**, chaque étape étant validée par toi avant la suivante.

| Ordre | Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|---|
| 1 | Navigation | À partir des parcours validés dans [docs/parcours](../parcours/parcours-utilisateurs-p4.md), proposer une arborescence de navigation par métier pour le backoffice et les espaces connectés, avec les entrées visibles selon le rôle. Présenter cette arborescence pour revue avant son intégration. | **Tu valides l'arborescence proposée** pour chaque rôle et chaque espace. Les tâches fréquentes sont accessibles en deux clics au plus. |
| 2 | Charte et design system commun | Définir une seule charte (couleurs, typographie, espacements, boutons, formulaires, tableaux, messages, états vides) et une bibliothèque de composants de gabarits Django partagés par les **trois interfaces** : site public, espaces connectés (espace membre/consultant et espace pourvoyeur d'emploi/client) et backoffice. Prévoir les états propres à chaque espace sans recréer les composants. | **Tu valides la charte.** Un composant n'existe qu'une fois et les interfaces publiques, membre/consultant, client et backoffice l'utilisent. |
| 3 | Implémentation des parcours et reprise des écrans | Après validation de la navigation et de la charte, implémenter les comportements et écrans prévus par les parcours validés : adhésion puis promotion membre → consultant, accès client après confirmation d'email, recherche du roster, demande de contact avec ou sans mission, confidentialité choisie par le consultant, rôles internes et règles de suivi. Migrer les interfaces vers les composants communs et effectuer une revue sur mobile et bureau. | **Tu valides le rendu et les parcours implémentés** dans les espaces membre/consultant, client et backoffice. Les changements métier validés sont appliqués; le reste du comportement est préservé. Tests verts. |
| 4 | R12 | Découper les vues volumineuses et retirer le code mort en même temps que la reprise des écrans. Les 360 tests servent de filet de sécurité. | Comportement inchangé, imports et routes inutiles supprimés. |
| 5 | Outils (optionnel) | *Nice to have, non bloquant pour clore le P4.* Ruff : jeu de règles modéré (erreurs, imports et variables inutilisés), migrations exclues, sans reformater tout le code. Vulture : audit ponctuel du code jamais appelé, à vérifier à la main (faux positifs fréquents avec Django). | Aucun critère de sortie : à ajouter si le temps le permet, sans bloquer R12. |
