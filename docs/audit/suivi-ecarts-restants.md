# Écarts restant à traiter

Mis à jour le 2026-12-08. Liste de travail courante : ne contient **que des tâches encore ouvertes**, classées par priorité. Les audits de recherche, de chiffrage et les décisions par thème qui ont servi à les identifier sont clos ; une fois leurs écarts traités ou tranchés, ils ont été retirés de `docs/audit/` pour garder une lecture claire. Les évolutions issues de l'audit « interface et réseau de contacts » (lots 1 à 12 de [TODO.md](../../TODO.md)) sont toutes livrées : le document de notes a été supprimé, son historique est dans git.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans le back-office (Paramètres du site, rubrique « Protection des données ») : la politique de confidentialité, les CGU et le règlement du roster l'affichent alors à la place de « en cours d'obtention ». La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées de [cron.md](../deploy/cron.md) (**envoi des e-mails en file, chaque minute**, purge des inscriptions, levée des suspensions, purge des données échues, newsletter, sauvegarde), puis effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |
| E-mails | Relever la limite d'e-mails par heure de LWS quand elle sera connue. D'ici là, la file envoie 30 e-mails par passage avec un plafond de 100 par heure (paramètres du site, rubrique « Envoi des e-mails ») : ajuster si besoin, après observation de la page « File d'e-mails ». | Le plafond réglé est inférieur à la limite réelle, avec une marge pour la lettre d'information et les e-mails immédiats. |

