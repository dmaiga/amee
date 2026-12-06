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
| 1 | Implémentation des parcours et reprise des écrans | Suivre le découpage courant dans [`TODO.md`](../../TODO.md) et le [cadrage des tableaux de bord](../parcours/tableaux-de-bord-p4-cadrage.md). D’abord fiabiliser les états et actions des tableaux de bord pourvoyeur, membre-consultant et Bureau; ensuite relier les écrans restants des parcours validés (contact et collaborations, décisions Bureau, contexte multi-rôle). Effectuer une revue sur mobile et bureau. | **Tu valides le rendu et les parcours implémentés** dans les espaces membre/consultant, client et backoffice. Les changements métier validés sont appliqués; le reste du comportement est préservé. Tests verts. |
| 2 | R12 | Découper les vues volumineuses et retirer le code mort en même temps que la reprise des écrans. Les 360 tests servent de filet de sécurité. | Comportement inchangé, imports et routes inutiles supprimés. |
| 3 | Outils (optionnel) | *Nice to have, non bloquant pour clore le P4.* Ruff : jeu de règles modéré (erreurs, imports et variables inutilisés), migrations exclues, sans reformater tout le code. Vulture : audit ponctuel du code jamais appelé, à vérifier à la main (faux positifs fréquents avec Django). | Aucun critère de sortie : à ajouter si le temps le permet, sans bloquer R12. |

## P5 — Revue des profils et des formulaires

À engager après la reprise P4 des tableaux de bord et des parcours prioritaires.

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Profils et formulaires | Faire une revue d’ensemble du profil personnel membre et du profil consultant/roster : inventaire des champs et de leur utilité, types et validations, ordre et regroupement des formulaires, champs obligatoires ou facultatifs, visibilité, recherche et usages dans les parcours. Respecter la séparation métier entre données personnelles modifiables librement et données du dossier consultant qui peuvent déclencher une revalidation. Évaluer une structure exploitable pour les données répétables et vérifiables — par exemple des certifications dans un modèle associé avec organisme émetteur, dates et justificatif, et des expertises standardisées plutôt qu’un texte difficile à filtrer — sans figer les champs ni migrer les données avant la proposition. | Un état des lieux des formulaires, modèles et usages, puis une proposition validable qui couvre l’agencement, les champs et relations, les impacts sur les profils existants, la recherche/filtrage, les migrations et les règles de revalidation. Implémenter après validation de la proposition et de la stratégie de reprise des données. |
