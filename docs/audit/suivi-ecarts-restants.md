# Écarts restant à traiter

Mis à jour le 2026-12-08. Liste de travail courante : ne contient **que des tâches encore ouvertes**, classées par priorité. Les audits de recherche, de chiffrage et les décisions par thème qui ont servi à les identifier sont clos ; une fois leurs écarts traités ou tranchés, ils ont été retirés de `docs/audit/` pour garder une lecture claire. Les évolutions issues de l'audit « interface et réseau de contacts » (lots 1 à 12 de [TODO.md](../../TODO.md)) sont toutes livrées : le document de notes a été supprimé, son historique est dans git.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans le back-office (Paramètres du site, rubrique « Protection des données ») : la politique de confidentialité, les CGU et le règlement du roster l'affichent alors à la place de « en cours d'obtention ». La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées de [cron.md](../deploy/cron.md) (**envoi des e-mails en file, chaque minute**, purge des inscriptions, levée des suspensions, purge des données échues, newsletter, sauvegarde), puis effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P2 — Évolutions issues de la revue UX (lots 13 à 24)

Le détail des lots est dans [TODO.md](../../TODO.md) ; les décisions sont dans [docs/conception/](../conception/README.md). Cette table ne contient que **ce que tu dois valider ou fournir**.

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Conception | Relire les six documents de [docs/conception/](../conception/README.md) (état « décisions prises, à valider »). | Chaque document est confirmé ou corrigé; les corrections sont reportées avant le lot concerné. |
| Texte profil privé | Relire le message affiché sur le tableau de bord (ébauche dans [identite-visibilite-acces.md](../conception/identite-visibilite-acces.md)). | Texte final validé avant le lot 22. |
| Consentement | Rédiger la phrase de consentement au partage des informations de base, affichée à l'inscription. Elle doit être cohérente avec la politique de confidentialité et le récépissé APDP. | Texte validé avant le lot 22; la politique de confidentialité est mise à jour en même temps. |
| Revue visuelle | Examiner l'écran pilote du lot 15 sur téléphone et ordinateur. | Tailles, états et allure validés avant les lots 16 et 17. |
| Modèles d'identité | Valider la répartition proposée par l'étude du lot 23. | Décision écrite sous le lot 23 avant toute migration. |
| Groupe de gestion | Confirmer les quatre personnes et leurs rôles avant d'exécuter le seed en production. | Liste confirmée; premier SUPERADMIN créé par `createsuperuser`. |
| Adresses réelles | Fournir et vérifier la liste des vraies adresses des membres du Bureau (déposée dans `input/`), puis valider le remplacement des adresses actuelles des seeds (`…@amee.com`, qui ne sont pas les leurs). | Liste confirmée avant le lot 24 ; le remplacement met à jour les comptes existants sans doublon ni envoi d'e-mail. Non urgent. |
