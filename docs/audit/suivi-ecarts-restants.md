# Écarts restant à traiter

> Profil : DevOps et propriétaire. Régime : opérationnel (éditable, tenu à jour à chaque déploiement).

Liste de travail courante, **hors code** : ce qui reste à faire sur le serveur, dans le back-office, ou à valider par le propriétaire. Elle ne contient que des lignes encore ouvertes ; une ligne réalisée et vérifiée est **supprimée**. Le développement est dans [TODO.md](../../TODO.md), les décisions dans [JOURNAL_DECISIONS.md](../JOURNAL_DECISIONS.md), l'exploitation dans [deploy.md](../deploy.md) et [deploy/cron.md](../deploy/cron.md).

Dernier déploiement : 2026-12-12 (code `2e184a9`, 12 migrations appliquées, cron installés).

## 1. Serveur distant

| Réf. | À faire | Critère de sortie |
|---|---|---|
| Erreurs de cron | Ajouter `CRON_MAILTO=<adresse>` dans le `.env` du serveur, puis relancer `./scripts/installer_cron.sh`. | `crontab -l` montre `MAILTO` renseigné. |
| Surveillance | Quinze minutes après une installation de cron, puis de temps en temps : `ls -l logs/`, lire `cron-courrier.log`, `cron-videos.log`, `cron-newsletter.log`. | Les fichiers existent et restent vides (une erreur n'est visible que là). |
| Sauvegarde | Vérifier qu'une sauvegarde `.gpg` datée du jour existe dans `~/amee_backups` après 04h00, et **tester une restauration** sur une base jetable. | Fichier du jour ; restauration réussie. |
| Vidéos | Téléverser une vraie vidéo : elle doit être convertie (ffmpeg 7.0.2 installé dans `~/.local/bin`, un seul fil). | Statut « Prête », `cron-videos.log` vide. |
| Dépendances | `pip install -r requirements.txt` échoue sur le serveur (« No matching distribution found for Django==5.1.15 ») alors que cette version est installée. À comprendre (index ou version de pip) avant le prochain changement de `requirements.txt`. | `pip install -r requirements.txt` passe. |
| Corbeille | Premier passage de la purge en simulation : `python manage.py purger_donnees_anciennes --dry-run` (la corbeille du CMS est vidée après 30 jours). | Le compteur « élément(s) de la corbeille » correspond à la corbeille du back-office. |

## 2. Tests manuels à faire (non couverts par les tests automatiques)

- Inscription d'un pourvoyeur : e-mail reçu, lien vers le bon domaine ; « Mot de passe oublié ».
- Un message du formulaire de contact apparaît dans « Messages reçus » et part à l'adresse de contact.
- Contrôle visuel des trois espaces sur ordinateur et téléphone ; retours à renvoyer à Claude Design.
- Parcours d'un signalement de bout en bout : dépôt, affectation d'un enquêteur (il reçoit notification et e-mail), décision, sanction.

## 3. À garder en tête

| Réf. | Ce qui reste | Critère |
|---|---|---|
| Sauvegardes hors serveur | Copier régulièrement `~/amee_backups` ailleurs ; garder la phrase `BACKUP_GPG_PASSPHRASE` hors du serveur. | Une copie récente hors du serveur. |
| APDP | Quand le récépissé arrive, renseigner sa référence exacte dans les paramètres du site (les pages légales disent « en cours d'obtention » d'ici là). | Numéro et portée vérifiés à réception. |
