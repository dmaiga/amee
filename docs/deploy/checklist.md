# Check-list de mise en production

Ordre à suivre, du premier déploiement (reprise de l'ancien site MariaDB) aux mises à jour courantes. Chaque étape technique a un **script** : on lance le script, on ne retape pas les commandes. Les cases se cochent au fil de l'eau ; les précautions détaillées sont dans [attentions.md](attentions.md), les tâches planifiées dans [cron.md](cron.md).

| Script | Rôle |
|---|---|
| `scripts/migrer_depuis_mariadb.sh DUMP.sql MEDIAS.tar.gz` | **Une seule fois** : schéma, import de l'ancienne base, reprise des données, médias, identifiants, statiques, rapport |
| `scripts/deployer.sh` | Chaque mise à jour : sauvegarde, code, dépendances, migrations, statiques, contrôles, redémarrage |
| `scripts/verifier_deploiement.sh https://domaine` | Après chaque déploiement : pages, HTTPS, fichiers privés, espaces protégés, `check --deploy`, rapport |
| `scripts/sauvegarder.sh` | Sauvegarde base + `media/` + fichiers privés (appelé par `deployer.sh` et par cron) |
| `python manage.py rapport_base` | Effectifs et points bloquants de la base, sans donnée personnelle (code de sortie 1 si bloquant) |

## A. Avant le jour J

- [ ] **Base PostgreSQL sur cPanel** (PostgreSQL Databases) : créer la base et l'utilisateur, puis **« Add User To Database » avec ALL PRIVILEGES** (sans cela l'erreur est « no pg_hba.conf entry »). cPanel ajoute lui-même le préfixe du compte (`c2769971c_`) : ne pas le retaper, et reporter dans `.env` les noms **exactement** comme affichés.
- [ ] **PostgreSQL 13 minimum** (Django 5.1 épinglé dans `requirements.txt`) ; PostgreSQL 14+ permettrait de revenir à Django 5.2 LTS, à demander à l'hébergeur (voir [attentions.md](attentions.md)). Base **vide** créée, avec son utilisateur.
- [ ] Python de l'hébergeur compatible, environnement virtuel créé : `python -m venv .venv && .venv/bin/pip install -r requirements.txt` (pas d'`uv`, pas de Django 6).
- [ ] Domaine en **HTTPS** valide ; si le site est derrière un proxy : `SECURE_PROXY_SSL_HEADER_ENABLED=True`.
- [ ] SMTP réel testé (envoi d'un message depuis le serveur) ; SPF et DKIM configurés pour le domaine de `DEFAULT_FROM_EMAIL`.
- [ ] **Fichiers privés** : par défaut `<projet>/private_media` (rien à renseigner), jamais dans le dossier publié par le serveur web ; les scripts le passent en `chmod 700`. Les **sauvegardes**, elles, vont **hors du dossier du code** (`BACKUP_DIR=~/amee_backups`) et, idéalement, aussi copiées hors du serveur.
- [ ] **Fichiers statiques et médias servis par Apache** (Django ne les sert pas quand `DEBUG=False`) : dans le dossier racine du domaine (cPanel > Domaines > « Racine du document »), créer deux liens vers le code. Sans eux, le site s'affiche sans style ni images.

```bash
RACINE=~/test.amee-ml.com        # à remplacer par la « racine du document » réelle du domaine
ln -s ~/repositories/amee/staticfiles "$RACINE/static"
ln -s ~/repositories/amee/media       "$RACINE/media"
# jamais de lien vers private_media
```

- [ ] **Permissions** (hébergement cPanel/Passenger) : Passenger doit pouvoir *traverser* les dossiers jusqu'à l'application, sans pouvoir les lister. Sinon : « Passengerfile.json … Permission denied (errno=13) ».

```bash
chmod 711 ~ ~/repositories ~/repositories/amee     # traversée seulement (rwx--x--x)
chmod 600 ~/repositories/amee/.env                 # le secret reste lisible par le seul propriétaire
namei -l ~/repositories/amee/passenger_wsgi.py     # en cas de doute: montre le dossier qui bloque
```

- [ ] Code déposé sur le serveur (`git clone`), branche `main`, tests verts en développement.
- [ ] `.env` créé à partir de **`.env.production.example`** (`cp .env.production.example .env && chmod 600 .env`, jamais versionné ; ne pas modifier le modèle sur le serveur) avec au minimum :

```dotenv
SECRET_KEY=<générée : python -c "from django.core.management.utils import get_random_secret_key as g; print(g())">
DEBUG=False
ALLOWED_HOSTS=domaine.tld,www.domaine.tld
CSRF_TRUSTED_ORIGINS=https://domaine.tld,https://www.domaine.tld
SITE_URL=https://domaine.tld
DB_NAME=...
DB_USER=...
DB_PASSWORD=...
DB_HOST=localhost
DB_PORT=5432
# EMAIL_BACKEND: ne rien mettre, DEBUG=False choisit le SMTP
EMAIL_HOST=mail.amee-ml.com
EMAIL_PORT=465
EMAIL_USE_SSL=True
EMAIL_USE_TLS=False
EMAIL_HOST_USER=support@amee-ml.com
EMAIL_HOST_PASSWORD=...
DEFAULT_FROM_EMAIL=AMEE <support@amee-ml.com>
CONTACT_EMAIL=contact@amee-ml.com        # réception du formulaire de contact, distincte de l'expéditeur
# PRIVATE_MEDIA_ROOT: ne rien mettre (défaut <projet>/private_media)
BACKUP_DIR=/home/c2769971c/amee_backups
BACKUP_GPG_PASSPHRASE=<phrase longue, gardée aussi hors du serveur>
REDEMARRAGE=touch tmp/restart.txt        # commande qui relance l'application (Passenger/cPanel)
# SECURE_PROXY_SSL_HEADER_ENABLED=True   # seulement derrière un proxy HTTPS
```

- [ ] **Serveur de test avec les vraies données** : ne pas installer le cron de la lettre d'information ni renvoyer d'accès à de vrais comptes depuis `test.amee-ml.com` (les e-mails partent pour de bon).
- [ ] **Ne pas activer** `SECURE_HSTS_INCLUDE_SUBDOMAINS` ni `SECURE_HSTS_PRELOAD` (voir [attentions.md](attentions.md)).

## B. Copie de l'ancien site (jour J, sur l'ancien serveur)

L'ancien site continue d'écrire : **mettre l'ancien site en maintenance (ou couper les écritures) avant la copie**, sinon les inscriptions faites entre la copie et la bascule sont perdues.

```bash
# 1. Base MariaDB. Le mot de passe est demandé au clavier (jamais en argument : il resterait dans l'historique).
mysqldump --single-transaction --default-character-set=utf8mb4 --skip-comments \
  -u UTILISATEUR -p NOM_DE_LA_BASE > amee_$(date +%Y%m%d).sql

# 2. Médias (dossier media/ de l'ancien site, depuis sa racine)
tar czf amee_media_$(date +%Y%m%d).tar.gz media

# 3. Empreintes pour vérifier le transfert, puis copie vers le nouveau serveur
sha256sum amee_*.sql amee_media_*.tar.gz > empreintes.txt
```

- [ ] Ne **pas** utiliser `--complete-insert` (le script d'import le refuse).
- [ ] Copie vers le nouveau serveur dans un dossier **hors du dépôt git** (ex. `~/reprise/`), puis `sha256sum -c empreintes.txt` côté nouveau serveur.
- [ ] Les deux fichiers contiennent des données personnelles : les supprimer du serveur une fois la reprise validée (garder une copie chiffrée hors serveur).

## C. Reprise (nouveau serveur, une seule fois)

```bash
cd /chemin/vers/amee
scripts/migrer_depuis_mariadb.sh ~/reprise/amee_AAAAMMJJ.sql ~/reprise/amee_media_AAAAMMJJ.tar.gz
```

Le script s'arrête à la première erreur, demande une confirmation avant chaque étape qui écrit, et refuse de tourner sur une base qui contient déjà des comptes. Il fait, dans l'ordre :

1. contrôle du `.env`, du dump, de l'archive ;
2. `migrate` (schéma neuf) ;
3. import en **simulation** puis réel (`scripts/import_legacy_mariadb.py`) ;
4. **reprise des données importées** (`reprise_donnees_importees`) : les migrations de données ne s'exécutent pas sur des lignes importées après coup, cette commande en rejoue l'effet — adresses considérées comme confirmées, ancien rôle `CLIENT` devenu `POURVOYEUR`, galeries de l'ancien site publiées, périodes de cotisation reprises, transactions rattachées à une opération de caisse, identifiants `CON-AAAA-NNN` des consultants validés ;
5. médias : extraction dans `media/`, puis `fichiers_prives` (déplace CV, diplômes, justificatifs, photos de profil hors de `media/` ; **recompression irréversible** : l'archive d'origine est la copie de secours) ;
6. identifiants membres `MEM-AAAA-NNN` manquants (`corriger_ids_membres`) ;
7. miniatures, `collectstatic`, `check --deploy`, `rapport_base`.

Vérifier dans la sortie :

- [ ] l'import ne signale ni erreur ni `SKIP … no Django model` inattendu (« missing required » = colonnes nouvelles remplies par défaut, normal) ;
- [ ] les effectifs du rapport final correspondent à l'ancien site (comptes par rôle, adhésions, consultants, transactions) ;
- [ ] « Aucun point bloquant » ;
- [ ] `check --deploy` : seuls `security.W005` et `security.W021` sont tolérés.

### Identifiants et Bureau : seulement si le rapport le demande

Les identifiants des membres ne bougent pas à l'import ; `corriger_ids_membres` n'attribue que ceux qui manquent. Le mandat du Bureau et ses membres sont repris avec la base. Si le rapport signale « aucun mandat avec des membres » ou des comptes du Bureau absents :

```bash
python manage.py seed_mandat                 # puis relire et approuver le mot du président dans le back-office
python manage.py seed_board_roles
HISTCONTROL=ignorespace                      # puis une ESPACE devant la ligne suivante (mot de passe hors historique)
 python manage.py seed_members_be --password "<mot de passe provisoire>" --confirmer-production
python manage.py seed_board_membership
```

**Attention aux adresses** : les comptes du seed portent des adresses de départ en `@amee.com`, qui ne sont pas celles des personnes (et ce domaine ne nous appartient pas). Ne lancer `seed_members_be` que si ces comptes **n'existent pas déjà** sous leur vraie adresse (sinon : doublons), puis corriger chaque adresse dans le backoffice. `rapport_base` signale les comptes restés en `@amee.com`.

Ordre obligatoire. Les comptes créés partagent le mot de passe provisoire : chacun le remplace par « Mot de passe oublié ». Aucun e-mail n'est envoyé par ces commandes.

## D. Mise en service

- [ ] Compte administrateur : le SUPERADMIN de l'ancien site est repris ; sinon `python manage.py createsuperuser`. Se connecter, **changer le mot de passe**.
- [ ] Back-office > **Paramètres du site** : coordonnées, tarifs, référence APDP (si reçue), plafond et lot d'e-mails.
- [ ] **Tâches planifiées** ([cron.md](cron.md)) : file d'e-mails chaque minute, purges, levée des suspensions, newsletter, puis sauvegarde en dernier. Premier passage de chaque commande en `--dry-run`.
- [ ] Première **sauvegarde** manuelle (`scripts/sauvegarder.sh`) et **test de restauration** sur une base jetable.
- [ ] Redémarrer l'application.
- [ ] `scripts/verifier_deploiement.sh https://domaine.tld` : tout au vert.
- [ ] Tests à la main : inscription pourvoyeur (e-mail reçu, lien vers le bon domaine), « Mot de passe oublié », connexion d'un consultant et d'un membre du Bureau, une photo et un CV visibles (et un fichier privé refusé sans connexion), formulaire de contact.
- [ ] Bascule du DNS vers le nouveau serveur ; ancien site conservé en lecture seule quelques semaines.

## E. Retour arrière

Avant la bascule du DNS, rien d'irréversible n'a touché l'ancien site : il suffit de ne pas basculer. Après la bascule, restaurer la dernière sauvegarde (`pg_restore`/`psql` + archives) ou remettre le DNS sur l'ancien serveur, en sachant que les inscriptions faites entre-temps ne sont que sur le nouveau.

## F. Mises à jour courantes

```bash
cd /chemin/vers/amee
scripts/deployer.sh                       # sauvegarde, git pull, pip, migrations, statiques, contrôles, redémarrage
scripts/verifier_deploiement.sh https://domaine.tld
```

- Les migrations sont **toujours** versionnées avec le code ; `makemigrations` ne se lance jamais en production (le script refuse si des migrations manquent).
- Le script s'arrête avant `migrate` si des fichiers suivis ont été modifiés sur le serveur.

## G. Les 48 premières heures

- [ ] Page « File d'e-mails » du back-office : aucun échec qui s'accumule ; sinon vérifier SMTP et plafond.
- [ ] **Retrouver une erreur 500** : la page affiche une référence (8 caractères). La trace complète est dans `logs/amee.log` du projet : `grep -B2 -A40 RÉFÉRENCE ~/repositories/amee/logs/amee.log`. Avant ce journal, la trace partait seulement dans le journal Passenger de l'hébergeur (`~/logs/`).
- [ ] Journaux de l'application et des crons (`/var/log/amee/`) : pas d'« Échec d'envoi », pas d'erreur 500.
- [ ] `python manage.py rapport_base` : aucun point bloquant.
- [ ] Les premières inscriptions arrivent et sont traitées par le Bureau.

## H. Bascule de `test.amee-ml.com` vers `amee-ml.com`

Le serveur de test porte une **copie** de l'ancienne base prise le jour du test : pendant ce temps, l'ancien site (application `amee_v001`, domaine principal, `~/public_html/.htaccess`) a continué à recevoir des inscriptions. La bascule reprend donc **les données fraîches de l'ancien site**, pas celles du test.

- [ ] Valider le test : parcours à la main (inscription, mot de passe oublié, formulaire de contact reçu sur `CONTACT_EMAIL`, connexion Bureau/consultant/membre, CV et photos), file d'e-mails sans échec, `scripts/verifier_deploiement.sh` au vert.
- [ ] **Geler l'ancien site** (maintenance ou écritures coupées), puis refaire les copies de la section B : nouveau `mysqldump` et nouvelle archive `media/`, avec empreintes.
- [ ] Sauvegarder le serveur de test si on veut garder ses données de test (`scripts/sauvegarder.sh`), puis **vider la base PostgreSQL** (cPanel > PostgreSQL Databases : supprimer et recréer la base, la rattacher à l'utilisateur avec ALL PRIVILEGES) et supprimer `media/` et `private_media/` du projet. Le script de reprise exige une base vide.
- [ ] Dans `.env`, remplacer le domaine : `ALLOWED_HOSTS=amee-ml.com,www.amee-ml.com`, `CSRF_TRUSTED_ORIGINS=https://amee-ml.com,https://www.amee-ml.com`, `SITE_URL=https://amee-ml.com`. Les liens des e-mails en dépendent.
- [ ] Relancer `scripts/migrer_depuis_mariadb.sh` avec les **nouveaux** fichiers (section C).
- [ ] **Passage du domaine à la nouvelle application** : cPanel > « Setup Python App », modifier l'URL/le domaine de l'application `amee` pour `amee-ml.com` (c'est cPanel qui réécrit le `.htaccess` du domaine ; ne pas l'éditer à la main). L'ancienne application `amee_v001` est arrêtée ou retirée du domaine.
- [ ] Liens statiques et médias dans la racine du document de `amee-ml.com` (`~/public_html`). Elle contient les anciens **dossiers** `static/` et `media/` de l'ancien site : les renommer d'abord (`mv ~/public_html/media ~/public_html/media_ancien`, idem `static`) une fois l'ancien site arrêté, puis créer les liens de la section A. `ln -s` sur un dossier existant placerait le lien *dedans*, sans effet.
- [ ] Certificat HTTPS valide pour `amee-ml.com` (et `www` si utilisé) ; `scripts/verifier_deploiement.sh https://amee-ml.com`.
- [ ] Crons de production complets ([cron.md](cron.md)), première sauvegarde et test de restauration, phrase `BACKUP_GPG_PASSPHRASE` renseignée.
- [ ] Retirer le sous-domaine de test (ou le protéger par mot de passe) : il contient une copie des données personnelles. Supprimer aussi les dumps et archives restés sur le serveur (`~/amee_v001/dump/`) après validation, en gardant une copie chiffrée hors serveur.
- [ ] Les 48 premières heures : section G.

