# Écarts restant à traiter

Mis à jour le 2026-12-07. Liste de travail courante : ne contient **que des tâches encore ouvertes**, classées par priorité. Les audits de recherche, de chiffrage et les décisions par thème qui ont servi à les identifier sont clos ; une fois leurs écarts traités ou tranchés, ils ont été retirés de `docs/audit/` pour garder une lecture claire. Ce fichier et [pistes-ux-reseau-contact.md](pistes-ux-reseau-contact.md) (évolutions à confirmer, pas encore des tâches) sont les deux seuls documents courants de ce dossier.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge des inscriptions, levée des suspensions et newsletter), puis effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P2 — Important

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Emails d'accès | Ajouter un bouton de renvoi dédié des emails d'accès (au-delà des renvois déjà en place pour membres et pourvoyeurs), et retirer le message d'inscription qui laisse deviner qu'une adresse est déjà utilisée. | Un échec d'envoi reste visible et rattrapable sans révéler l'existence d'un compte. |
| Mise en contact | Donner au Bureau une vue de suivi des demandes de mise en contact (en attente, refusées, plafonds atteints) pour repérer un abus. | Portée exacte de cette vue (filtres, actions possibles) à valider. |
| Django 5.2 | Le code a été écrit en visant Django 6 ; seuls quelques tests valident son comportement sous Django 5.2, imposé par l'hébergeur (voir contraintes de déploiement). Parcourir les écrans principaux et ajouter des tests de rendu ciblés. | Pas de régression silencieuse constatée sur les parcours principaux. |

## P3 — Confort

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Fichiers | Générer des miniatures (Pillow) pour les images de profil, de galerie et d'articles ; décider d'une analyse antivirus des fichiers déposés ; purger les brouillons de formulaire contenant des pièces sensibles au-delà du délai actuel. | Décision antivirus (oui/non, outil) ; le reste n'a pas de critère bloquant. |
| Outils (optionnel) | Ruff : jeu de règles modéré (erreurs, imports et variables inutilisés), migrations exclues, sans reformater tout le code. Vulture : audit ponctuel du code jamais appelé, à vérifier à la main (faux positifs fréquents avec Django). | Aucun critère de sortie : à ajouter si le temps le permet. |
