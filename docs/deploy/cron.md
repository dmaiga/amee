# Tâches planifiées (cron)

> Régime : opérationnel. Source unique : [crontab.serveur.txt](crontab.serveur.txt) (chemins réels du serveur LWS). Ici, seulement ce qu'il faut savoir en un coup d'œil.

## Les 8 tâches

| Quand | Commande Django | Rôle | Journal (`logs/`) |
|---|---|---|---|
| chaque minute | `envoyer_courrier_en_file` | envoie les e-mails en attente | `cron-courrier.log` |
| toutes les 5 min | `traiter_videos` | convertit les vidéos téléversées (ffmpeg) | `cron-videos.log` |
| 03h15 | `purger_inscriptions` | supprime comptes jamais confirmés (7 j), candidats sans dossier (60 j), journal anti-abus | `cron-purges.log` |
| 03h30 | `lever_suspensions` | rend visibles les consultants dont la suspension est échue | `cron-purges.log` |
| 03h45 | `purger_donnees_anciennes` | supprime les données échues, **corbeille du CMS après 30 jours** | `cron-purges.log` |
| 03h50 | `purger_fichiers_orphelins` | supprime les fichiers privés sans ligne en base | `cron-purges.log` |
| 04h00 | `scripts/sauvegarder.sh` | sauvegarde chiffrée (base, fichiers privés, médias) | `cron-sauvegarde.log` |
| toutes les 15 min | `envoyer_newsletter` | annonces de publications et mises en avant | `cron-newsletter.log` |

La sauvegarde passe **après** les purges. Le fichier de référence utilise `flock -n` pour les tâches fréquentes (pas de chevauchement).

## Installer ou modifier

```bash
cd ~/repositories/amee
./scripts/installer_cron.sh        # copie l'ancien crontab dans ~/amee_backups, installe le fichier de référence
crontab -l                         # contrôle
```
Pour changer une tâche : modifier `crontab.serveur.txt`, pousser, `git pull` sur le serveur, relancer le script. Retour arrière : `crontab ~/amee_backups/crontab_avant_<date>.txt`.
`CRON_MAILTO` (dans `.env`) = adresse qui reçoit les erreurs que cron ne redirige pas vers `logs/` ; vide = aucun e-mail.

## Vérifier (après installation, puis de temps en temps)

- `ls -l ~/repositories/amee/logs/` : les journaux `cron-courrier.log`, `cron-videos.log`, `cron-newsletter.log` restent **vides ou presque** ; une erreur n'est visible que là. `cron-purges.log` contient les comptes de chaque passage.
- `ls -lt ~/amee_backups | head` : une sauvegarde `.gpg` datée du jour après 04h00.
- Back-office > « File d'e-mails » : aucun échec qui s'accumule.

## Premier passage d'une purge

Toujours en simulation : `python manage.py purger_donnees_anciennes --dry-run` (idem `purger_inscriptions`, `purger_fichiers_orphelins`). Raccourcir une durée de conservation supprime au passage suivant tout ce qui devient échu : simuler d'abord.

## Ce que chaque tâche ne fait jamais

| Tâche | Garde-fou |
|---|---|
| `purger_donnees_anciennes` | ne supprime jamais un ticket non résolu, une enquête ouverte, une sanction en cours, un bannissement, une conversation d'une relation active ; un message de contact encore « Nouveau » reste |
| `purger_inscriptions` | ne supprime que des comptes **sans paiement ni dossier** |
| `lever_suspensions` | ne lève jamais une suspension en attente d'examen par le Conseil (niveau 3) |
| `purger_fichiers_orphelins` | ne touche qu'aux fichiers de plus de 2 jours (1 jour pour la zone temporaire) ; les originaux de vidéos en échec partent après 30 jours |
| `envoyer_courrier_en_file` | 5 tentatives (5 min, 30 min, 2 h, 12 h) puis « Échec », visible et relançable dans le back-office ; un plantage peut, rarement, renvoyer un e-mail déjà parti |

## Réglages utiles

- **Courrier** : « E-mails par passage » et « Plafond d'e-mails par heure » dans les paramètres du site ; le plafond doit rester nettement au-dessus du lot.
- **Lettre d'information** : `NEWSLETTER_LOT_MAX` × 4 passages par heure doit rester sous la limite horaire de l'hébergeur (limite 150/h : 35). N'annonce que les publications datées du 15/12/2026 ou après. Envoie de vrais e-mails : jamais sur une base de démonstration reliée à un vrai SMTP.
- **Vidéos** : `FFMPEG_BIN`, `VIDEO_THREADS` (1), `VIDEO_PRESET` (`veryfast` si lent), `VIDEO_TRAITEMENT` (False = jamais de conversion), `VIDEO_TRAITEMENT_TIMEOUT` (1800 s), `VIDEO_MAX_MB` (300). Une vidéo « en cours » depuis plus de timeout + 5 min repart en attente ; une conversion échouée garde son original et se relance depuis le back-office.
- **Sauvegarde** : `BACKUP_GPG_PASSPHRASE` obligatoire en pratique (sans elle, rien n'est chiffré) ; tester une restauration après toute modification du script. Les sauvegardes contiennent encore les données purgées jusqu'à leur expiration (`BACKUP_RETENTION_JOURS`).
