# Écarts restant à traiter

Mis à jour le 2026-12-10. Liste de travail courante : ne contient **que des tâches encore ouvertes**, classées par priorité. Les audits de recherche, de chiffrage et les décisions par thème qui ont servi à les identifier sont clos ; une fois leurs écarts traités ou tranchés, ils ont été retirés de `docs/audit/` pour garder une lecture claire. Les évolutions issues de l'audit « interface et réseau de contacts » (lots 1 à 12 de [TODO.md](../../TODO.md)) sont toutes livrées : le document de notes a été supprimé, son historique est dans git.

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

## P3 — Vidéos : améliorations à prévoir plus tard

Le traitement des vidéos téléversées est volontairement simple (statuts, un script ffmpeg, un cron de secours). Rien de ci-dessous ne bloque la mise en ligne ; à reprendre quand le volume ou l'usage le demande.

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Vidéo — serveur | Vérifier sur LWS que ffmpeg est disponible (ou installer un binaire statique et renseigner `FFMPEG_BIN`), activer le cron `traiter_videos` de [crontab.serveur.txt](../deploy/crontab.serveur.txt), puis téléverser une vraie vidéo de test. Mesurer la durée de conversion et la charge sur l'hébergement. | Une vidéo de plusieurs dizaines de Mo est convertie sans dépasser les limites de l'hébergeur ; sinon réduire `VIDEO_PRESET` ou garder YouTube pour les longues vidéos. |
| Vidéo — files d'attente | Si les envois deviennent fréquents ou simultanés : remplacer le lancement par sous-processus et le cron par une vraie file de tâches (Celery/RQ ou équivalent), avec nombre de traitements parallèles borné. | Plusieurs envois à la suite sont traités sans se gêner ni saturer le serveur. |
| Vidéo — suivi | Afficher la progression (pourcentage) et la durée du traitement ; prévenir par e-mail la personne qui a envoyé la vidéo (prête ou en échec) ; alerte sur le tableau de bord quand une conversion échoue. | Un échec est vu sans ouvrir la liste des vidéos. |
| Vidéo — vignette | Générer une image d'aperçu (poster) avec ffmpeg pour les fichiers téléversés, utilisée par les cartes du site et pour la couverture des galeries. | Une carte de vidéo téléversée montre une vraie image au lieu du fond vert. |
| Vidéo — formats | Accepter en entrée d'autres formats (.mov iPhone, .mkv, .avi) puisque ffmpeg sait les convertir ; revoir alors la liste des types acceptés et le contrôle du contenu. | Un .mov d'iPhone est accepté, converti et lisible partout. |
| Vidéo — qualité | Proposer le choix de la qualité à l'envoi (720p par défaut, 1080p pour un spot important) et prévenir quand une vidéo dépasse 30 s pour une couverture de galerie. | Le Bureau choisit sans toucher aux réglages techniques. |
| Vidéo — nettoyage | Purger les fichiers orphelins : dossier temporaire `private_media/videos/tmp`, originaux d'échecs anciens, fichiers des vidéos restées longtemps dans la corbeille. | Le disque ne grossit pas sans raison ; une commande de purge planifiée. |
| Vidéo — diffusion | Pour des vidéos très regardées : diffusion adaptative (plusieurs qualités, HLS) ou hébergement externe, la lecture d'un fichier téléversé consommant la bande passante du serveur. | Décision prise selon la fréquentation réelle. |
