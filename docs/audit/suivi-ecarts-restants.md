# Écarts restant à traiter

Mis à jour le 2026-12-06. Ce fichier est la liste de travail courante. Il ne contient **que des tâches encore ouvertes**, classées par priorité. Les anciens audits décrivent l'historique et ne doivent pas être lus comme une nouvelle liste de tâches.

Sources rapprochées : [a-traiter-backend.md](a-traiter-backend.md), [decisions-ecarts-roster.md](decisions-ecarts-roster.md), [dette-technique.md](dette-technique.md), [ecarts-cdc-roster.md](ecarts-cdc-roster.md), [ecarts-docs-code.md](ecarts-docs-code.md), puis les suivis plus récents de [registre-risques.md](registre-risques.md). Quand un ancien constat contredit un suivi récent ou une décision ultérieure, c'est la décision et le suivi récents qui déterminent la tâche restante.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge, levée de suspension, rappels, newsletter) et effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P4 — Reprise UX des espaces et des parcours

Constat : le backoffice a été construit fonction Django par fonction Django, sans réflexion sur le travail réel des utilisateurs. Il en résulte une navigation à plat, des écrans chargés et des composants recréés à chaque page. La reprise se fait **dans l'ordre ci-dessous**, chaque étape étant validée par toi avant la suivante.

| Ordre | Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|---|
| 1 | Profils, formulaires et modèles | Suivre le découpage en cinq étapes de [`TODO.md`](../../TODO.md) : inventorier les profils et formulaires, examiner paiements/historiques, concevoir les données répétables du roster, proposer l’architecture et la faire valider avant implémentation. | Livrer un état des lieux et une proposition couvrant champs, relations, validations, agencement, usages des paiements et historique, recherche/filtrage et reprise des données. Éviter les sources de vérité concurrentes et les compensations dans les vues. Aucune migration avant validation de la proposition et de la stratégie de reprise. |
| 2 | R12 | Après la reprise des profils, découper les vues volumineuses, retirer le code mort, les imports/routes inutilisés et réexaminer les écarts de suivi déjà couverts ou devenus obsolètes. Les tests automatisés servent de filet de sécurité. | Comportement restant préservé, code mort et écarts obsolètes retirés du suivi, points toujours ouverts explicitement recensés, tests verts. |
| 3 | Outils (optionnel) | *Nice to have, non bloquant pour clore le P4.* Ruff : jeu de règles modéré (erreurs, imports et variables inutilisés), migrations exclues, sans reformater tout le code. Vulture : audit ponctuel du code jamais appelé, à vérifier à la main (faux positifs fréquents avec Django). | Aucun critère de sortie : à ajouter si le temps le permet, sans bloquer R12. |
