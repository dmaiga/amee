# Tâches planifiées (cron)

Liste complète des tâches à installer en production, à cocher au fur et à mesure pour vérifier qu'aucune n'a été oubliée. Détail de chaque tâche ci-dessous ; les précautions communes (chemins absolus, dossier de logs) sont rappelées une fois, pas répétées à chaque tâche.

## À installer

- [ ] Envoi des e-mails en file — **chaque minute** (voir « File d'e-mails »)
- [ ] Conversion des vidéos téléversées — **toutes les 5 minutes**, seulement si ffmpeg est installé (voir « Conversion des vidéos ») ; facultatif, laissé désactivé tant que les vidéos passent par des liens
- [ ] Purge des inscriptions abandonnées — quotidienne, 03h15
- [ ] Levée des suspensions échues — quotidienne, 03h30
- [ ] Purge des données échues (messages, tickets, signalements, notifications) — quotidienne, 03h45
- [ ] Lettre d'information (nouvelles publications et mises en avant du Bureau) — **toutes les 15 minutes** (voir « Lettre d'information »)
- [ ] Sauvegarde (base + fichiers) — quotidienne, 04h00, **après** les tâches ci-dessus

**Serveur LWS : fichier prêt à charger**, avec les chemins réels du projet et de l'environnement virtuel : [crontab.serveur.txt](crontab.serveur.txt). Installation : `scripts/installer_cron.sh` (garde une copie de l'ancien crontab puis installe ce fichier ; à la main : `crontab docs/deploy/crontab.serveur.txt`).

## Précautions communes à toutes les tâches

- Utiliser des **chemins absolus** et l'interpréteur de l'environnement virtuel (`.venv/bin/python`) : cron n'a pas le même environnement qu'un terminal.
- **cPanel reformate le crontab** après l'installation (il ajoute `SHELL` avant chaque tâche et remplace `MAILTO` par l'adresse du compte) : sans conséquence, car chaque tâche redirige ses sorties vers un fichier de logs, aucun e-mail n'est envoyé par cron.
- Les commandes Django lisent le `.env` du projet : toujours `cd` vers la racine du projet avant de les lancer.
- Créer le dossier de logs (`/var/log/amee/`) et vérifier ses droits ; surveiller les fichiers de log, une erreur n'est visible que là.
- Si l'hébergeur (cPanel) propose « Tâches Cron » plutôt qu'un vrai crontab : coller la commande telle quelle, avec le chemin absolu de l'environnement virtuel.

## File d'e-mails: chaque minute

Deux canaux, fixés par le catalogue `amee/courrier.py`. **Immédiat** (jamais écrit en base) : confirmation d'adresse, lien de mot de passe (définition, renvoi, réinitialisation), « mot de passe oublié », formulaire de contact et « un compte existe déjà » (qui doit répondre aussi lentement qu'une inscription normale). **Différé** : tout le reste (mises en relation, mission confirmée, demande de retour, tickets, sanctions, adhésion enregistrée). Un e-mail différé est déposé dans la file et part au passage suivant de la commande.

```cron
# Chaque minute
* * * * * cd /chemin/vers/amee && .venv/bin/python manage.py envoyer_courrier_en_file >> /var/log/amee/courrier.log 2>&1
```

- Quand rien n'est dû, la commande s'arrête aussitôt (une requête). Sinon elle envoie au plus un lot (`--lot N`, sinon « E-mails par passage » des paramètres du site, 50 par défaut).
- **Plafond horaire** : « Plafond d'e-mails par heure » (paramètres du site, 150 par défaut : l'application n'est pas encore exploitée, relever si le besoin apparaît ; il doit rester nettement supérieur au lot, sinon un seul passage épuise le budget de l'heure et les e-mails suivants attendent). La commande déduit ce qu'elle a déjà envoyé dans la dernière heure : le plafond ne peut pas être dépassé par la file, quel que soit le rythme du cron. À régler **sous** la limite réelle de l'hébergeur, avec une marge pour ce qui n'y passe pas : e-mails immédiats et lettre d'information (`NEWSLETTER_LOT_MAX` par passage).
- Reprises : 5 tentatives (attentes de 5 min, 30 min, 2 h, 12 h) puis statut « Échec » ; une erreur n'arrête jamais le reste du lot. Deux passages simultanés ne prennent jamais le même e-mail (verrou PostgreSQL).
- Le contenu est supprimé dès l'envoi ; un e-mail en échec le garde jusqu'à sa remise en file, son abandon ou sa purge.
- Suivi : « File d'e-mails » dans le back-office (Bureau et SUPERADMIN), avec « Remettre en file » et « Abandonner » ; une alerte apparaît sur le tableau de bord en cas d'échec.
- **Corbeille du CMS** : les articles, ressources, opportunités, galeries, photos et vidéos supprimés y restent 30 jours (durée fixe), puis sont supprimés définitivement avec leurs fichiers.
- Premier passage en `--dry-run` : annonce ce qui partirait, sans rien envoyer.
- Un passage qui plante en plein envoi peut, rarement, renvoyer un e-mail déjà parti (au moins une fois, jamais zéro).

## Conversion des vidéos: toutes les 5 minutes

Une vidéo téléversée dans le back-office attend dans une zone privée, est convertie par ffmpeg (MP4 720p léger, H.264 + AAC), puis l'original est supprimé. Le traitement est lancé juste après l'envoi ; ce cron est le **filet de sécurité** (reprise d'une vidéo oubliée ou d'un processus interrompu).

```cron
*/5 * * * * cd /chemin/vers/amee && /usr/bin/flock -n /tmp/amee-videos.lock .venv/bin/python manage.py traiter_videos >> logs/cron-videos.log 2>&1
```

- **ffmpeg doit être installé sur le serveur** (`ffmpeg -version`). S'il est absent, rien n'est converti : les vidéos sont publiées telles quelles, comme avant, et ce cron n'est pas nécessaire. Sur un hébergement mutualisé, demander à l'hébergeur ou indiquer un binaire statique dans `FFMPEG_BIN`.
- Statuts visibles dans Vidéos (back-office) : « En attente de conversion », « Conversion en cours », « Conversion échouée » (message d'erreur au survol, bouton « Relancer », l'original est conservé).
- Une vidéo « en cours » depuis plus de `VIDEO_TRAITEMENT_TIMEOUT` + 5 minutes repart toute seule en attente.
- Réglages (`.env`) : `FFMPEG_BIN`, `VIDEO_TRAITEMENT` (False = jamais de conversion), `VIDEO_TRAITEMENT_AUTO` (False = seulement par le cron), `VIDEO_PRESET` (`veryfast` si le serveur est lent), `VIDEO_TRAITEMENT_TIMEOUT` (1800 s), `VIDEO_MAX_MB` (taille maximale de l'original, 300).
- La conversion consomme du processeur et peut dépasser les limites d'un hébergement mutualisé : surveiller `logs/cron-videos.log` après les premiers envois.

## Purge des inscriptions abandonnées: quotidienne

Supprime les comptes jamais confirmés (7 jours), les candidats sans dossier (60 jours) et le journal anti-abus (7 jours).

```cron
# Tous les jours à 03h15
15 3 * * * cd /chemin/vers/amee && .venv/bin/python manage.py purger_inscriptions >> /var/log/amee/purge.log 2>&1
```

- Premier passage en `--dry-run` pour voir ce qui serait supprimé.
- Seuils réglables : `--jours-confirmation 7` et `--jours-dossier 60`.
- Ne supprime que des comptes **sans paiement ni dossier**. Sans cette tâche, le journal anti-abus grossit sans fin et les comptes jamais confirmés restent en base.
- La suppression d'un compte efface aussi ses fichiers (photo et sa miniature) du disque : signal générique (`accounts/signals.py`, `post_delete`), pour qu'aucune pièce sensible ne reste orpheline.

## Levée des suspensions échues: quotidienne

Remet visibles les consultants dont la suspension (1 à 3 mois) est arrivée à terme et les prévient par email. Les suspensions en attente de l'examen du Conseil (niveau 3) ne sont **jamais** levées automatiquement.

```cron
# Tous les jours à 03h30
30 3 * * * cd /chemin/vers/amee && .venv/bin/python manage.py lever_suspensions >> /var/log/amee/suspensions.log 2>&1
```

- Sans cette tâche, un consultant suspendu le reste après sa date de fin, sauf levée manuelle depuis « Sanctions » dans le backoffice.

## Purge des données échues: quotidienne

Supprime, selon les durées réglées dans le back-office (Paramètres du site, « Durées de conservation ») : les conversations de la messagerie dont la relation n'est plus active et dont le dernier message est échu (avec leurs pièces jointes sur le disque), les tickets résolus échus, les signalements classés sans suite échus, les signalements avec sanction échus après la fin de ses effets, les notifications lues échues, les messages du formulaire de contact déjà traités et échus (jamais un message « Nouveau ») et le journal des e-mails (30 jours pour les envoyés, 90 pour les échecs, réglables ; un e-mail encore en attente n'est jamais supprimé).

```cron
# Tous les jours à 03h45
45 3 * * * cd /chemin/vers/amee && .venv/bin/python manage.py purger_donnees_anciennes >> /var/log/amee/purge-donnees.log 2>&1
```

**Fichiers privés orphelins** (chaque nuit, après les purges) : supprime les conversions de vidéo abandonnées (`videos/tmp`, plus d'un jour), les pièces de tickets ou de messagerie et les originaux de vidéo qu'aucune ligne ne référence (plus de deux jours), et les originaux de vidéos en échec depuis plus de 30 jours. `--dry-run` liste sans supprimer.

```cron
50 3 * * * cd /chemin/vers/amee && .venv/bin/python manage.py purger_fichiers_orphelins >> /var/log/amee/purge-fichiers.log 2>&1
```

- Premier passage en `--dry-run` : affiche le nombre d'éléments par catégorie sans rien supprimer. À faire avant d'activer la tâche, puis après tout changement de durée.
- Ne supprime **jamais** : un ticket non résolu, un dossier d'incident dont l'enquête est ouverte, une sanction qui produit encore un effet (suspension non levée, examen du Conseil en attente, personne encore sous surveillance), un bannissement, ni une conversation dont la relation est active.
- Les pièces jointes de la messagerie sont retirées du stockage privé en même temps que les messages (signal `post_delete`), sans fichier orphelin.
- Raccourcir une durée supprime au prochain passage tout ce qui devient échu : vérifier avec `--dry-run` d'abord.
- Les sauvegardes déjà réalisées contiennent encore les données supprimées jusqu'à leur propre expiration (`BACKUP_RETENTION_JOURS`).

## Lettre d'information: toutes les 15 minutes

Un seul circuit, une seule commande, pour les deux sortes d'envois :

- **Nouveautés** : dès qu'une publication paraît sur le site (article ou opportunité publique, **datée du 15/12/2026 ou après**, réglage `NEWSLETTER_A_PARTIR_DU`), les abonnés en sont informés dans un seul e-mail. Chaque publication est marquée « annoncée » (champ `newsletter_le`) : elle ne repart jamais. On attend `NEWSLETTER_DELAI_REGROUPEMENT_MIN` (30 min) après la dernière publication pour grouper plusieurs publications dans un e-mail, et pour laisser le temps de se raviser (un contenu dépublié entre-temps n'est pas annoncé) ; une publication ne attend jamais plus de `NEWSLETTER_ATTENTE_MAX_H` (4 h).
- **Mise en avant** : le Bureau choisit un ou plusieurs contenus publics (actualité, opportunité, ressource, album, vidéo), même anciens (Backoffice > Newsletter > « Mettre un contenu en avant », ou le bouton sur la fiche d'un article, d'une opportunité, d'une ressource, d'un album, ou dans le formulaire d'une vidéo). Un premier lot de 25 part au clic ; la commande envoie le reste.

```cron
*/15 * * * * cd /chemin/vers/amee && .venv/bin/python manage.py envoyer_newsletter >> /var/log/amee/newsletter.log 2>&1
```

- **Pourquoi 15 minutes** : c'est assez fréquent pour qu'une annonce parte dans l'heure et qu'un grand envoi se termine dans la journée, sans coût quand il n'y a rien à faire (le passage s'arrête tout de suite). Le plus court (5 min) n'apporte rien à cause du délai de regroupement ; le plus long (4 h) retarderait les annonces et étalerait les gros envois sur plusieurs jours.
- **Limites de l'hébergeur** : `NEWSLETTER_LOT_MAX` (100 par défaut) est le nombre d'e-mails par passage ; **×4 par heure** avec ce rythme. Le régler **sous** le tiers de la limite horaire de l'hébergeur (ex. limite de 150/h : `NEWSLETTER_LOT_MAX=35`). Un envoi interrompu reprend au passage suivant sans doubler personne.
- Premier passage en `--dry-run` : montre ce qui serait envoyé, sans rien envoyer ni marquer.
- Envoie de vrais e-mails : ne jamais la lancer sur une base de démonstration reliée à un vrai SMTP.
- **Délivrabilité** : configurer SPF et DKIM pour le domaine de `DEFAULT_FROM_EMAIL`, sinon les envois finissent en courrier indésirable. Chaque e-mail porte son lien (et l'en-tête) de désabonnement en un clic.
- Les anciennes demandes jamais confirmées (avant la suppression de la double confirmation) sont supprimées au bout de 7 jours par `purger_inscriptions`.
- Droit à l'effacement : le Bureau supprime une adresse depuis « Newsletter » dans le backoffice ; l'export CSV ne contient que les abonnés.

## Sauvegarde (base + fichiers): quotidienne

Dump de la base PostgreSQL, archives de `PRIVATE_MEDIA_ROOT` et `media/`, chiffrement gpg si `BACKUP_GPG_PASSPHRASE` est définie, purge des sauvegardes de plus de `BACKUP_RETENTION_JOURS` (30 par défaut). Détail du script : [../deploy.md#9-sauvegardes](../deploy.md#9-sauvegardes).

```cron
# Tous les jours à 04h00, après les trois tâches ci-dessus
0 4 * * * cd /chemin/vers/amee && ./scripts/sauvegarder.sh >> /var/log/amee/sauvegarde.log 2>&1
```

- Nécessite `pg_dump` et, pour le chiffrement, `gpg` sur le serveur.
- **Sans `BACKUP_GPG_PASSPHRASE`, rien n'est chiffré** : le script l'affiche explicitement dans sa sortie (donc dans le log) ; à ne jamais laisser ainsi en production.
- Tester une restauration du dump et des archives avant l'ouverture, et après toute modification du script.
