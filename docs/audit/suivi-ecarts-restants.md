# Écarts restant à traiter

> Profil : DevOps et propriétaire. Régime : opérationnel (éditable, tenu à jour à chaque déploiement).

Liste de travail courante, **hors code** : ce qui reste à faire sur le serveur, dans le backoffice, ou à valider par le propriétaire. Elle ne contient que des lignes encore ouvertes : une ligne réalisée et vérifiée est **supprimée**. Le travail de développement est dans [TODO.md](../../TODO.md) ; les décisions prises sont dans [JOURNAL_DECISIONS.md](../JOURNAL_DECISIONS.md).

## 1. Serveur distant : tâches planifiées (cron)

Le fichier de référence est [crontab.serveur.txt](../deploy/crontab.serveur.txt), le détail de chaque tâche est dans [cron.md](../deploy/cron.md). État relevé avec `crontab -l` le 2026-12-10. **Mise à jour en une commande** : `scripts/installer_cron.sh` (contrôle le fichier, sauvegarde l'ancien crontab, demande confirmation, puis remplace tout le crontab par le contenu du fichier de référence).

| Tâche | Quand | État relevé | À faire |
|---|---|---|---|
| File d'e-mails (`envoyer_courrier_en_file`) | chaque minute | active, avec `flock` | Rien. Vérifier de temps en temps `logs/cron-courrier.log`. |
| Purge des inscriptions | 03h15 | active | Rien. |
| Levée des suspensions | 03h30 | active | Rien. |
| Purge des données échues | 03h45 | active | Rien (couvre aussi les messages de contact traités, sans changer la ligne). |
| Sauvegarde | 04h00 | active | Vérifier qu'une sauvegarde récente existe dans `~/amee_backups`. |
| Lettre d'information (`envoyer_newsletter`) | toutes les 15 minutes | **active, mais sans `flock`** ; l'ancienne ligne du lundi est en commentaire | **1.** Vérifier tout de suite que le code déployé est à jour (voir ci-dessous). **2.** Remplacer la ligne par celle de crontab.serveur.txt (avec `flock`). **3.** Régler `NEWSLETTER_LOT_MAX` dans `.env`. **4.** Retirer les deux lignes en commentaire du lundi. |
| Conversion des vidéos (`traiter_videos`) | toutes les 5 minutes | absente (voulu) | Rien tant que les vidéos passent par des liens. |

**Contrôle urgent avant tout le reste** : la ligne `*/15` est déjà active. Avec une **ancienne** version du code, `envoyer_newsletter` toutes les 15 minutes enverrait aux abonnés les publications des 30 derniers jours. Vérifier :
```
git log --oneline -1        # doit montrer b1eb882 ou un commit plus récent
python manage.py envoyer_newsletter --dry-run
```
La réponse attendue est « Rien à annoncer (publications datées du 15/12/2026 ou après) ». Si le code n'est pas à jour ou si le `--dry-run` montre une édition, **commenter la ligne `*/15` aussitôt**, puis déployer (`git pull`, `migrate`, redémarrage).

## 2. Serveur distant : à exécuter une fois

| Réf. | À faire | Critère de sortie |
|---|---|---|
| Base | `python manage.py rapport_base` ; si un compte pourvoyeur sans profil est bloquant (votre compte de test), `python manage.py reprise_donnees_importees` en simulation, puis `--appliquer`. | « Aucun point bloquant ». |
| Comptes `@amee.com` | Si `rapport_base` en signale, corriger leur adresse dans le backoffice ou les désactiver (adresses de départ des seeds, domaine qui n'est pas le nôtre). | Plus d'avertissement. |
| Miniatures | Après le déploiement des images : `python manage.py regenerer_miniatures`. | Les images des cartes se chargent légères. |
| Vérification de déploiement | `python manage.py check --deploy` (seuls `security.W005` et `security.W021` sont tolérés). | Aucun autre avertissement. |
| Test d'envoi | `python manage.py tester_email <adresse>` avec la vraie configuration SMTP. | Le message arrive, pas en indésirables (SPF et DKIM du domaine de `DEFAULT_FROM_EMAIL`). |

## 3. Backoffice : réglages à renseigner (Paramètres du site)

| Réf. | À faire | Critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte (rubrique « Association et site », Protection des données). Les pages légales l'affichent alors à la place de « en cours d'obtention ». | Numéro et portée vérifiés à réception, sans annoncer une conformité non confirmée. |
| Copies des messages de contact | Rubrique « E-mails » : cocher la case des copies et saisir les adresses des personnes qui suivent le formulaire de contact. | Le statut affiche « Copies actives ». |
| WhatsApp et réseaux sociaux | Rubrique « Association et site » : numéro WhatsApp avec indicatif (ex. 22376560306) et adresses LinkedIn, Facebook, YouTube, Instagram, X (seuls les réseaux renseignés s'affichent). | Le bouton WhatsApp et les icônes apparaissent sur le site. |
| Questions fréquentes | Relire les 4 questions de départ (Paramètres, Questions fréquentes) : texte et montants. | Les réponses sont exactes. |
| Spot du colloque | Publier la vidéo sur YouTube (publique ou non répertoriée, intégration autorisée), coller son lien dans le CMS (Vidéo, Lien), puis supprimer le fichier de 30 Mo du serveur. | Le spot se lit sur le site sans charger un fichier lourd. |
| Contrôle du formulaire | Écrire un message depuis le formulaire de contact : il doit apparaître dans « Messages reçus » avec la pastille « Nouveau » et partir à l'adresse de contact. | Message vu et copie reçue. |

## 4. Validations attendues du propriétaire (lots 18 à 24)

Le détail des lots est dans [TODO.md](../../TODO.md) ; les décisions de conception sont dans [docs/conception/](../conception/README.md).

| Réf. | Ce qui reste à faire | Ce que tu valides |
|---|---|---|
| Conception | Relire les documents de [docs/conception/](../conception/README.md) encore à l'état « décisions prises, à valider ». | Chaque document est confirmé ou corrigé avant le lot concerné. |
| Texte profil privé | Relire le message affiché sur le tableau de bord (ébauche dans [identite-visibilite-acces.md](../conception/identite-visibilite-acces.md)). | Texte final validé avant le lot 22. |
| Consentement | Rédiger la phrase de consentement au partage des informations de base, affichée à l'inscription ; cohérente avec la politique de confidentialité et le récépissé APDP. | Texte validé avant le lot 22. |
| Modèles d'identité | Valider la répartition proposée par l'étude du lot 23. | Décision écrite avant toute migration. |
| Groupe de gestion | Confirmer les quatre personnes et leurs rôles avant d'exécuter le seed en production. | Liste confirmée ; premier SUPERADMIN créé par `createsuperuser`. |

## 5. Vidéos : simplifier plus tard

Le principe est tranché : le lien est le cas courant, le fichier téléversé reste exceptionnel. Rien ci-dessous ne bloque la mise en ligne.

| Réf. | Ce qui reste à faire | Critère de sortie |
|---|---|---|
| Simplifier le traitement | Revoir le traitement des fichiers téléversés pour le rendre minimal (par exemple accepter un MP4 ou WebM déjà converti à la main, sans statuts ni cron), ou conserver une conversion unique et simple. À trancher avant tout nouveau développement vidéo. | Une décision écrite : ce qu'on garde et ce qu'on retire (`cms/video_traitement.py`, commande `traiter_videos`, réglages `VIDEO_*`). |
| Serveur | Seulement si la conversion est conservée : vérifier ffmpeg sur le serveur, activer le cron, tester avec une vraie vidéo. | Une vidéo de plusieurs dizaines de Mo est traitée sans dépasser les limites de l'hébergeur. |
| Vignette | Image d'aperçu pour les fichiers téléversés (les liens YouTube et Vimeo en ont déjà une). | Une carte de vidéo téléversée montre une vraie image. |
| Nettoyage | Purger les fichiers orphelins : `private_media/videos/tmp`, originaux d'échecs anciens, fichiers des vidéos restées longtemps dans la corbeille. | Le disque ne grossit pas sans raison ; purge planifiée. |
