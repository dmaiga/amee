# Commandes de gestion Django

Toutes les commandes personnalisées du projet sont centralisées dans `backoffice/management/commands/`. Depuis la racine du dépôt, elles se lancent avec `python manage.py <commande>`; Django fournit aussi ses commandes intégrées (`migrate`, `runserver`, `collectstatic`, etc.).

Pour afficher les arguments d'une commande : `python manage.py help <commande>`.

## Comptes et données de départ

| Commande | Usage | Précaution |
|---|---|---|
| `seed_comptes_test` | Crée les comptes locaux SUPERADMIN, BUREAU, COMPTA, MEMBER, CONSULTANT et POURVOYEUR; le compte BUREAU couvre aussi le parcours membre-consultant. | Base locale et `DEBUG=True` seulement. Tous ont le mot de passe `test1234`. Identifiants listés dans `help` et [docs/deploy.md](../../../docs/deploy.md). |
| `seed_mandat` | Crée/active le mandat de départ. | Vérifier le mandat actif et son texte avant usage. |
| `seed_board_roles` | Crée les fonctions du Bureau manquantes. | Ajoute les fonctions manquantes; ne supprime pas celles déjà présentes. |
| `seed_members_be --password <mot-de-passe>` | Importe les membres prévus pour le Bureau et leurs adhésions/cotisations. | Noms réels, mais adresses de départ en `@amee.com` (pas celles des personnes). Le mot de passe est exigé seulement quand des comptes manquent; hors développement, `--confirmer-production` l'est aussi (risque de doublons si les vrais comptes existent déjà). Aucun email n'est envoyé. Ne pas réutiliser le mot de passe de test. |
| `seed_board_membership` | Lie les membres du Bureau aux fonctions du mandat actif. | À exécuter après `seed_mandat`, `seed_board_roles` et `seed_members_be`. |
| `seed_demo` | Jeu de données de démonstration pour les revues UI/UX : 24 consultants (dont 3 privés, 2 indisponibles, des photos), 5 membres, 5 pourvoyeurs, une trentaine d'appels à mission avec candidatures, invitations, missions et retours, mises en relation, conversations avec messages non lus, notifications, actualités et opportunités, tickets, paiements. Option `--reset`. | Base locale et `DEBUG=True` seulement (appelle `seed_comptes_test` d'abord). Comptes de démonstration en `@demo.example.test`, mot de passe `test1234`. Relançable sans doublon. Aucun e-mail n'est envoyé. |
| `seed_groupe_gestion` | Donne l'accès de gestion aux quatre personnes de départ (un SUPERADMIN, deux BUREAU, un COMPTA), à partir de `backoffice/seed_adresses.py`. | Adresses réelles du groupe dans `seed_adresses.py` (même fichier que les listes des deux seeds ci-dessus). Un compte absent est créé sans mot de passe ni e-mail (« Mot de passe oublié »); un compte présent n'est pas modifié. Hors développement, `--confirmer-production` est exigé. |

Les anciens seeds de faux clients, de fausses missions et de faux contenus CMS ont été supprimés. Ne pas les recréer dans l'application.

## Maintenance et opérations

| Commande | Usage | Précaution |
|---|---|---|
| `reprise_donnees_importees [--appliquer]` | Rejoue sur les données importées de l'ancienne base l'effet des migrations de données (comptes confirmés, rôle `CLIENT` -> `POURVOYEUR`, galeries, périodes de cotisation, opérations de caisse, identifiants consultants). | Simulation par défaut ; à lancer une fois, juste après `scripts/import_legacy_mariadb.py` (fait par `scripts/migrer_depuis_mariadb.sh`). |
| `tester_email ADRESSE` | Envoie un e-mail de test avec la configuration SMTP réelle et affiche le serveur, le port et l'expéditeur utilisés (jamais le mot de passe). | Envoi réel quand `DEBUG=False` ; à lancer avant d'ouvrir le site. |
| `rapport_base` | Effectifs de la base, points bloquants et comptes restés en `@amee.com` (adresses de départ des seeds), sans donnée personnelle (code de sortie 1 si bloquant). | Lecture seule ; à lancer après chaque migration ou déploiement important. |
| `corriger_ids_membres [--dry-run]` | Attribue les identifiants `MEM-AAAA-NNN` manquants. | Utiliser `--dry-run` avant écriture. |
| `regenerer_miniatures [--force]` | Prépare les miniatures WebP des images publiques. | `--force` remplace les miniatures dérivées; les originaux restent inchangés. |
| `generer_miniatures_avatars [--force]` | Génère la miniature manquante des photos de profil déjà en base (comptes créés avant l'ajout du champ). | Idempotente sans `--force`; `--force` régénère aussi celles déjà présentes. |
| `fichiers_prives [--dry-run]` | Déplace les fichiers privés hors de `media/` et optimise les images. | Commencer par `--dry-run`; opérations sur les fichiers stockés. |
| `purger_inscriptions [--dry-run]` | Supprime certaines inscriptions abandonnées et purge le journal anti-abus. | Suppression en base; commencer par `--dry-run`. |
| `traiter_videos [--limite N]` | Convertit les vidéos téléversées en attente (MP4 720p léger) puis supprime les originaux. | Nécessite ffmpeg ; lancé juste après chaque envoi et par cron (5 min) comme filet de sécurité. Voir [cron.md](../../docs/deploy/cron.md). |
| `lever_suspensions` | Lève les suspensions de consultant arrivées à échéance. | Peut rétablir la visibilité dans le roster et notifier la personne. |
| `envoyer_newsletter [--dry-run] [--lot N] [--sujet TEXTE]` | Annonce aux abonnés les nouvelles publications du site (datées du 15/12/2026 ou après, une seule fois chacune) et envoie les mises en avant lancées par le Bureau, par lots. | À planifier toutes les 15 minutes ; ne fait rien s'il n'y a rien à envoyer. Envoi externe : faire `--dry-run` avant le premier envoi. |

Les commandes de production à planifier et leurs fréquences sont décrites dans [docs/deploy/cron.md](../../../docs/deploy/cron.md).

## Scripts hors Django

| Script | Usage | Précaution |
|---|---|---|
| `scripts/sauvegarder.sh` | Sauvegarde la base, `PRIVATE_MEDIA_ROOT` et `media/`, avec chiffrement gpg optionnel. | Voir [docs/deploy.md#9-sauvegardes](../../../docs/deploy.md#9-sauvegardes). |
| `scripts/migrer_depuis_mariadb.sh DUMP MEDIAS` | Première mise en service : import de l'ancienne base MariaDB et des médias, reprise des données, rapport. | Une seule fois, sur une base PostgreSQL vide. Voir [docs/deploy/checklist.md](../../docs/deploy/checklist.md). |
| `scripts/deployer.sh` | Mise à jour standard : sauvegarde, `git pull`, dépendances, migrations, statiques, contrôles, redémarrage. | S'arrête à la première erreur ; refuse si des migrations manquent. |
| `scripts/verifier_deploiement.sh URL` | Vérifications après déploiement (pages, HTTPS, fichiers privés, espaces protégés, Django). | Code de sortie 1 si une vérification échoue. |
