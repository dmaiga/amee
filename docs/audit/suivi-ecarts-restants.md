# Écarts restant à traiter

> Profil : DevOps et propriétaire. Régime : opérationnel (éditable, tenu à jour à chaque déploiement).

Liste de travail courante, **hors code** : ce qui reste à faire sur le serveur, dans le backoffice, ou à valider par le propriétaire. Elle ne contient que des lignes encore ouvertes : une ligne réalisée et vérifiée est **supprimée**. Le travail de développement est dans [TODO.md](../../TODO.md) ; les décisions prises sont dans [JOURNAL_DECISIONS.md](../JOURNAL_DECISIONS.md).

## 1. Serveur distant : tâches planifiées (cron)

Installées le 2026-12-10 avec `scripts/installer_cron.sh` depuis [crontab.serveur.txt](../deploy/crontab.serveur.txt) (file d'e-mails, purges, sauvegarde, lettre d'information toutes les 15 minutes avec `flock`) ; `NEWSLETTER_LOT_MAX` ajouté au `.env`. Le détail de chaque tâche est dans [cron.md](../deploy/cron.md).

| Réf. | À faire | Critère de sortie |
|---|---|---|
| Surveillance | Quinze minutes après l'installation, puis de temps en temps : `ls -l logs/` et lire `logs/cron-courrier.log` et `logs/cron-newsletter.log`. | Les fichiers existent et restent vides (une erreur n'est visible que là). |
| Sauvegarde | Vérifier qu'une sauvegarde récente existe dans `~/amee_backups` après le passage de 04h00. | Un fichier daté du jour. |
| Conversion des vidéos | Rien : volontairement absente tant que les vidéos passent par des liens. | — |

## 2. Vidéos : décision du 2026-12-12

Le traitement des fichiers téléversés est conservé tel quel ; on ne le simplifie pas. Il reste seulement deux actions sur le serveur.

| Réf. | À faire | Critère de sortie |
|---|---|---|
| ffmpeg | Installer ffmpeg sur le serveur (`ffmpeg -version`). | La commande répond. |
| Cron des vidéos | Décommenter la ligne `traiter_videos` de [crontab.serveur.txt](../deploy/crontab.serveur.txt), puis relancer `scripts/installer_cron.sh`. Les purges nocturnes sont déjà installées. | Une vidéo téléversée est convertie ; `logs/cron-videos.log` reste vide. |
| Fichiers orphelins | Aucune commande ne purge encore `private_media/videos/tmp` ni les originaux d'échecs anciens : à surveiller (disque) ou à écrire plus tard. | Le disque ne grossit pas sans raison. |
