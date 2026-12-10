# Précautions de déploiement

Toutes les précautions (« Attentions ») de [../deploy.md](../deploy.md), regroupées ici pour qu'on puisse les relire d'un coup plutôt que de les redécouvrir section par section. Même numérotation que le fichier principal.

## À ne pas faire: les deux pièges les plus faciles à reproduire par inadvertance

| Piège | Précaution |
|---|---|
| Activer HSTS sous-domaines ou preload (`SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`, dans `.env` ou `amee/settings.py`) | **Ne pas activer.** Décision du responsable du projet : aucun sous-domaine n'est prévu, et `preload` est quasi irréversible une fois le domaine soumis (liste codée en dur dans les navigateurs, retrait très lent). `check --deploy` signale ces deux points (`security.W005`, `security.W021`) : ce sont les **deux seuls avertissements attendus et tolérés** en production. Tout autre avertissement est à traiter avant l'ouverture. |
| Taper un mot de passe en argument de commande (ex. `seed_members_be --password "..."`) | **`HISTCONTROL=ignorespace`**, puis une espace devant la commande, systématiquement, avant de taper un mot de passe en ligne de commande — sinon il reste en clair dans l'historique du shell, consultable par quiconque a accès au compte. |

## Section 1: Prérequis

- Installer `requirements.txt` dans les deux environnements. Vérifier la version Python disponible sur l'hébergeur avant installation. La version de Django est un choix du responsable du projet, pas une contrainte de l'hébergeur sur Django lui-même : voir la ligne Base de données.
- **PostgreSQL 13 chez l'hébergeur (LWS) => Django 5.1.** Django 5.2 exige PostgreSQL 14 ou plus (« PostgreSQL 14 or later is required (found 13.23) ») et Django 6 aussi. Le projet est donc épinglé sur Django 5.1.15 (suite de tests complète validée sous cette version).
- **Dette à résorber** : Django 5.1 ne reçoit plus de correctifs de sécurité depuis décembre 2025 (et PostgreSQL 13 est lui aussi en fin de vie depuis novembre 2025). Demander à l'hébergeur une version PostgreSQL 14 ou plus, puis revenir à Django 5.2 LTS (supporté jusqu'en avril 2028) : changer la ligne de `requirements.txt`, lancer les tests, `pip install -r requirements.txt` ; aucune migration à créer. Ne pas contourner le contrôle de version de Django.
- Pas d'`uv` en déploiement. Pillow est requis (compression des images, contrôle des fichiers). `requirements-dev.txt` (Ruff, Vulture) ne s'installe jamais en production.
- Sans SMTP réel, plus d'email de confirmation ni d'accès: aucune inscription ne peut aboutir. Tester l'envoi avant ouverture.
- Les cookies sont sécurisés quand `DEBUG=False` (nécessite HTTPS).

## Section 2: Variables d'environnement

- `SECRET_KEY` unique par environnement. La changer invalide les sessions **et** les liens de confirmation en cours ; elle sert aussi à calculer les empreintes du journal anti-abus.
- `DEBUG=True` désactive les protections HTTPS : jamais en production.
- `CSRF_TRUSTED_ORIGINS` avec le schéma (`https://...`).
- `SITE_URL` sert à construire les liens des emails (confirmation, mot de passe) : mal renseignée, les liens pointent vers `localhost`.
- `SECURE_PROXY_SSL_HEADER_ENABLED=True` nécessaire derrière un proxy HTTPS, sinon la redirection HTTPS peut boucler.
- `ANTIABUS_PROXY_DE_CONFIANCE=True` activé à tort : un robot peut falsifier son adresse IP et contourner les limites anti-abus. Laisser `False` si le doute existe.
- `NEWSLETTER_LOT_MAX` à régler selon la limite horaire de l'hébergeur.
- **Conversion des vidéos** : si `ffmpeg` est installé, une vidéo téléversée est convertie (MP4 720p léger) puis l'original est supprimé ; sinon elle est publiée telle quelle. Détails, réglages et cron : [cron.md](cron.md#conversion-des-vidéos-toutes-les-5-minutes).
- `VIDEO_MAX_MB` (300 par défaut) : taille maximale d'une vidéo téléversée dans une galerie. Sur cPanel/Apache/Passenger, la limite de l'hébergeur (taille de requête, durée d'envoi) peut être plus basse : tester un envoi réel de la taille visée avant de relever la valeur. Un envoi de plusieurs centaines de Mo peut échouer (durée, taille de requête) : compresser la vidéo avant l'envoi (visé : 20 à 60 Mo pour un spot d'une à deux minutes), ou préférer un lien YouTube (la bande passante et le disque du serveur sont comptés pour chaque lecture d'une vidéo téléversée).

## Section 3: Première installation

- Le dossier `PRIVATE_MEDIA_ROOT` doit exister, être inscriptible par l'application et **ne jamais être servi par le serveur web** (pas d'alias, pas de `location`).
- Le dossier `media/` (images publiques et vidéos téléversées des galeries) est servi par le serveur web; `DEBUG=False` ne le sert pas via Django. Les vidéos sont lues par plages d'octets par le navigateur : le serveur web doit les servir lui-même (c'est le cas d'Apache).
- `seed_members_be` crée des comptes aux adresses de départ `…@amee.com` (**pas celles des personnes** ; domaine qui n'est pas le nôtre : une réinitialisation de mot de passe ou une notification partirait chez un inconnu). Hors développement (`DEBUG=False`) il exige `--confirmer-production` et ne doit servir que si ces comptes n'existent pas déjà sous leur vraie adresse (sinon doublons). `rapport_base` compte les comptes restés en `@amee.com` ; les corriger dans le backoffice (vraie adresse) ou les désactiver.
- `seed_members_be` **exige `--password`** s'il y a des comptes à créer (il refuse avant d'écrire quoi que ce soit). Si tous les comptes existent déjà, il n'en faut pas: il ne complète alors que l'identifiant membre et ne touche ni au mot de passe ni au reste. **Il n'envoie jamais d'email.**
- Les 19 comptes partagent le mot de passe saisi: ils doivent le changer aussitôt via « Mot de passe oublié ». Ne pas réutiliser un mot de passe réel (voir le piège ci-dessus pour l'historique du shell).
- `seed_mandat` crée « Mandat 2025-2026 » avec un texte provisoire mais rédigé pour le mot du président (non politique, dans le sens de l'association), affiché tel quel sur le site public une fois approuvé : le relire et l'approuver depuis le backoffice avant l'ouverture, et revoir les dates du mandat.
- L'ordre compte pour les seeds: `seed_board_membership` a besoin du mandat, des fonctions et des membres.
- Les paramètres du site (coordonnées, tarifs) créés à la première visite changent l'affichage du site, pas les montants encaissés, que la trésorerie saisit à chaque paiement.
- Les comptes de test (`seed_comptes_test`) et leur mot de passe commun ne doivent **jamais** être créés ni utilisés en production; la commande refuse de s'exécuter avec `DEBUG=False` ou une base non locale.

## Section 4: Mise à jour du code

- Faire une **sauvegarde de la base avant `migrate`** (voir [cron.md](cron.md) / `scripts/sauvegarder.sh`).
- `makemigrations` ne se lance **jamais en production**: les migrations sont versionnées avec le code. Si `python manage.py makemigrations --check --dry-run` signale des changements en développement, les committer avant de déployer.
- Les migrations de données (identifiants consultants, accès des collaborations, confirmation des comptes existants) sont incluses et s'exécutent avec `migrate`.

## Section 5: Fichiers téléversés

- La recompression des images par `fichiers_prives` **réécrit les fichiers en place** (réduction à 1600 px, retrait des métadonnées): irréversible. Sauvegarder `media/` avant, ou utiliser `--skip-images`.
- Sans effet utile sur une base neuve (rien à déplacer).
- Sauvegarder `PRIVATE_MEDIA_ROOT` comme la base: ce sont des données personnelles.

## Tâches planifiées (cron) et sauvegardes

Précautions spécifiques à chaque tâche : voir [cron.md](cron.md), qui les garde avec leur commande plutôt que séparées ici.

## Section 8: Vérifications après déploiement

Pas de précaution propre à cette section au-delà de la liste elle-même: voir [../deploy.md](../deploy.md#8-après-chaque-déploiement-vérifications).
