# Écarts restant à traiter

Mis à jour le 2026-12-07. Ce fichier est la liste de travail courante. Il ne contient **que des tâches encore ouvertes**, classées par priorité. Les anciens audits décrivent l'historique et ne doivent pas être lus comme une nouvelle liste de tâches. Le lot P4 « Profils, formulaires et modèles » est terminé; les migrations ont été appliquées. Le lot R12 est en cours.

Sources rapprochées : [a-traiter-backend.md](a-traiter-backend.md), [decisions-ecarts-roster.md](decisions-ecarts-roster.md), [dette-technique.md](dette-technique.md), [ecarts-cdc-roster.md](ecarts-cdc-roster.md), [ecarts-docs-code.md](ecarts-docs-code.md), puis les suivis plus récents de [registre-risques.md](registre-risques.md). Quand un ancien constat contredit un suivi récent ou une décision ultérieure, c'est la décision et le suivi récents qui déterminent la tâche restante.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge des inscriptions, levée des suspensions et newsletter), puis effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P4 — Reprise UX des espaces et des parcours

Constat : le backoffice a été construit fonction Django par fonction Django, sans réflexion sur le travail réel des utilisateurs. Il en résulte une navigation à plat, des écrans chargés et des composants recréés à chaque page. La reprise se poursuit **dans l'ordre ci-dessous**.

| Ordre | Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|---|
| 1 | R12 | Les vues ont été réparties par domaine : portail client (missions, experts, collaborations) et membre (tableau de bord, roster, contenus, missions consultant) ; backoffice (trésorerie, membres, CMS, organisations, qualité, galeries). Finir la revue des alias historiques et des éventuels chemins morts, puis rapprocher les écarts de suivi du code actuel. | Conserver les URL et comportements utiles, supprimer seulement le code réellement inatteignable, puis vérifier les parcours et ne garder ici que les écarts encore ouverts. |
| 2 | Outils (optionnel) | *Nice to have, non bloquant.* Ruff : jeu de règles modéré (erreurs, imports et variables inutilisés), migrations exclues, sans reformater tout le code. Vulture : audit ponctuel du code jamais appelé, à vérifier à la main (faux positifs fréquents avec Django). | Aucun critère de sortie : à ajouter si le temps le permet, sans bloquer R12. |
