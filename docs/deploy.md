# Déploiement et exploitation

Ce fichier recense les opérations à faire à l'installation et à chaque mise à jour. Il est tenu à jour avec le code: tout nouvel élément d'exploitation (commande, variable, tâche) s'y ajoute.

**Pour déployer, suivre la [check-list de mise en production](deploy/checklist.md) : chaque étape a son script (`scripts/migrer_depuis_mariadb.sh`, `scripts/deployer.sh`, `scripts/verifier_deploiement.sh`).**

**Pour une question précise, les autres fichiers répondent plus vite que de relire celui-ci en entier :**
- **Quelle commande ou quel script fait quoi ?** → [catalogue central des commandes Django](../backoffice/management/README.md) (et `scripts/sauvegarder.sh`, section 9 ci-dessous).
- **Quelles précautions prendre avant d'agir ?** → [deploy/attentions.md](deploy/attentions.md), avec en tête les deux pièges les plus faciles à reproduire par inadvertance (HSTS, mot de passe en ligne de commande).
- **Quels cron installer, et lequel manque-t-il encore ?** → [deploy/cron.md](deploy/cron.md), liste à cocher.

Dernière mise à jour: 2026-12-08.

## 1. Prérequis

| Élément | Valeur |
|---|---|
| Python / Django | Django 5.1.15 (voir la note PostgreSQL ci-dessous), même version qu'en développement |
| Base de données | PostgreSQL 13 ou plus avec Django 5.1 ; PostgreSQL 14 ou plus pour revenir à Django 5.2 LTS |
| Dépendances | `pip install -r requirements.txt` |
| Messagerie | SMTP réel |
| Serveur web | HTTPS |

Précautions : [deploy/attentions.md#section-1-prérequis](deploy/attentions.md#section-1-prérequis).

## 2. Variables d'environnement (`.env`, jamais versionné)

Modèle: `.env.example`. Variables à renseigner en production:

| Variable | Rôle |
|---|---|
| `SECRET_KEY` | Clé secrète |
| `DEBUG` | `False` en production |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Domaine(s) du site |
| `DB_*` | Connexion PostgreSQL |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | SMTP |
| `SITE_URL` | Adresse publique (`https://...`), construit les liens des emails |
| `PRIVATE_MEDIA_ROOT` | Dossier des fichiers privés (voir section 5) |
| `SECURE_PROXY_SSL_HEADER_ENABLED` | `True` derrière un proxy HTTPS |
| `ANTIABUS_PROXY_DE_CONFIANCE` | `True` seulement derrière un proxy qui écrase `X-Forwarded-For` |
| `ANTIABUS_*` | Seuils anti-abus (défauts raisonnables, voir `.env.example`) |
| `NEWSLETTER_LOT_MAX` | Envois maximum par passage de la newsletter |
| `CONTACT_EMAIL` | Destinataire du formulaire de contact |
| `BACKUP_*` | Sauvegardes, voir section 9 |

Précautions : [deploy/attentions.md#section-2-variables-denvironnement](deploy/attentions.md#section-2-variables-denvironnement).

## 3. Première installation

À exécuter dans cet ordre, depuis la racine du projet, avec l'environnement virtuel actif.

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser          # crée un compte au rôle SUPERADMIN
python manage.py check --deploy
```

### Données de départ (base neuve)

Le dump de production est abandonné: la base est recréée. Pour les membres du Bureau:

```bash
python manage.py seed_mandat
python manage.py seed_board_roles
# HISTCONTROL=ignorespace d'abord, puis une espace devant la ligne ci-dessous (voir attentions.md)
 python manage.py seed_members_be --password "<mot de passe provisoire>"
python manage.py seed_board_membership
```

L'ordre compte : `seed_board_membership` a besoin du mandat, des fonctions et des membres. Détail des commandes : [catalogue central](../backoffice/management/README.md). Précautions : [deploy/attentions.md#section-3-première-installation](deploy/attentions.md#section-3-première-installation).

### Paramètres du site (coordonnées et tarifs)

À la première visite, le site crée ses paramètres avec les valeurs d'origine (adresse Hamdallaye ACI 2000, 5 000 / 10 000 / 100 000 FCFA). Les vérifier et les ajuster dans le backoffice, menu « Paramètres du site » (rôle Bureau).

### Comptes pour tester les interfaces (local uniquement)

```bash
python manage.py seed_comptes_test
```

Comptes et mot de passe commun (`test1234`), jamais en production :

| Nom d'utilisateur | Email de connexion | Rôle |
|---|---|---|
| `admin` | `admin@example.test` | SUPERADMIN |
| `bureau` | `bureau@example.test` | BUREAU |
| `compta` | `compta@example.test` | COMPTA |
| `membre` | `membre@example.test` | MEMBER |
| `consultant` | `consultant@example.test` | CONSULTANT |
| `pourvoyeur` | `pourvoyeur@example.test` | POURVOYEUR |

## 4. Mise à jour du code

Raccourci standardisé : `scripts/deployer.sh` (sauvegarde, code, migrations, statiques, contrôles, redémarrage ; sans toucher aux dépendances, qu'il signale seulement quand `requirements.txt` change), puis `scripts/verifier_deploiement.sh https://domaine`. Les commandes ci-dessous en sont le détail.

```bash
git pull
# seulement si requirements.txt a changé : pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
# puis redémarrer l'application
```

Précautions : [deploy/attentions.md#section-4-mise-à-jour-du-code](deploy/attentions.md#section-4-mise-à-jour-du-code) — en particulier, sauvegarder la base avant `migrate`.

## 5. Fichiers téléversés

| Dossier | Contenu | Servi par |
|---|---|---|
| `media/` | Images publiques (articles, galeries, logos) | Le serveur web |
| `PRIVATE_MEDIA_ROOT` | CV, diplômes, photos de profil, documents de mission, propositions, ressources et offres, justificatifs | **Uniquement** l'application (`/fichiers/...`), après contrôle des droits |

**Commande de mise en conformité** (à lancer une fois après une migration depuis un ancien environnement où ces fichiers étaient dans `media/`):

```bash
python manage.py fichiers_prives --dry-run     # voir d'abord
python manage.py fichiers_prives               # déplace + recompresse
python manage.py fichiers_prives --skip-images # déplace seulement
```

Précautions : [deploy/attentions.md#section-5-fichiers-téléversés](deploy/attentions.md#section-5-fichiers-téléversés) — la recompression est irréversible.

## 6. Tâches planifiées (cron)

Liste complète, commandes et précautions : [deploy/cron.md](deploy/cron.md). Tâches à installer : file d'e-mails (chaque minute), purge des inscriptions, levée des suspensions, purge des données échues, newsletter, sauvegarde (section 9).

## 7. Commandes de maintenance

Catalogue complet, avec l'usage et les précautions de chaque commande : [catalogue central des commandes Django](../backoffice/management/README.md).

## 8. Après chaque déploiement: vérifications

1. `python manage.py check --deploy` sans nouvel avertissement (les deux attendus : `security.W005`, `security.W021`, voir [deploy/attentions.md](deploy/attentions.md)).
2. La page d'accueil et `/login/` s'affichent en HTTPS.
3. Une inscription de test (pourvoyeur d'emploi) envoie bien l'email de confirmation et son lien pointe vers le bon domaine (`SITE_URL`).
4. Un fichier privé est refusé sans connexion: `https://domaine/fichiers/adhesion/cv/x.pdf` doit répondre 404 ou renvoyer vers la connexion, jamais un fichier.
5. `https://domaine/media/` ne liste pas de fichiers privés (CV, diplômes).
6. Le journal des erreurs ne contient pas d'« Échec d'envoi de l'email » (logger `amee`).

## 9. Sauvegardes

À sauvegarder ensemble: la base PostgreSQL, `PRIVATE_MEDIA_ROOT` et `media/`. Les trois contiennent des données personnelles ou des contenus publiés; les sauvegardes doivent être chiffrées ou protégées de la même façon. Tester une restauration avant l'ouverture.

**Script** : `scripts/sauvegarder.sh`. Produit, dans `BACKUP_DIR` (`.env`, défaut `<projet>/backups`) :
- un dump SQL de la base (`pg_dump`, format texte) ;
- une archive `tar.gz` de `PRIVATE_MEDIA_ROOT` (ignorée si absente ou introuvable) ;
- une archive `tar.gz` de `media/`.

Si `BACKUP_GPG_PASSPHRASE` est définie dans `.env`, chaque fichier produit est chiffré (`gpg --symmetric`, AES256) et la version en clair est supprimée. **Sans cette variable, rien n'est chiffré.** Purge ensuite les fichiers de plus de `BACKUP_RETENTION_JOURS` (défaut 30, `0` désactive la purge) dans `BACKUP_DIR`.

```bash
scripts/sauvegarder.sh
```

Cron et précautions : [deploy/cron.md#sauvegarde-base--fichiers-quotidienne](deploy/cron.md#sauvegarde-base--fichiers-quotidienne).
