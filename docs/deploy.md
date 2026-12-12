# Déploiement

> Régime : opérationnel (tenu à jour avec le code et les scripts). Le site est **en production** (`amee-ml.com`, hébergement LWS, Passenger, PostgreSQL). La partie 1 sert à réinstaller ou à monter un nouvel environnement ; la partie 2 sert à chaque mise à jour.

| Je veux… | Aller à |
|---|---|
| Mettre une nouvelle version en ligne | [Partie 2](#partie-2--mise-à-jour-courante) |
| Revenir en arrière | [Retour arrière](#retour-arrière) |
| Savoir quelle tâche planifiée fait quoi | [deploy/cron.md](deploy/cron.md) |
| Monter un nouvel environnement | [Partie 1](#partie-1--premier-déploiement-ou-réinstallation) |
| Connaître une commande Django | [catalogue des commandes](../backoffice/management/README.md) |

Trois scripts portent tout : `scripts/deployer.sh` (mise à jour), `scripts/verifier_deploiement.sh` (contrôle), `scripts/sauvegarder.sh` (sauvegarde). Le script de reprise de l'ancien site (`migrer_depuis_mariadb.sh`) ne sert qu'à la partie 1.

---

## Partie 2 : mise à jour courante

**Périmètre de `scripts/deployer.sh`** : contrôles, sauvegarde (base et fichiers), `git pull --ff-only`, migrations, `collectstatic`, `check --deploy`, redémarrage, rapport. Il n'installe **pas** les dépendances : il alerte seulement si `requirements.txt` a changé.

```bash
ssh <compte>@<serveur>
cd ~/repositories/amee
./scripts/deployer.sh                          # demande confirmation avant les migrations ; --yes pour ne rien demander
./scripts/verifier_deploiement.sh https://amee-ml.com
```

### Avant
- [ ] Les tests passent en développement, la branche `main` est poussée.
- [ ] Les migrations sont dans le dépôt (le script refuse si `makemigrations --check` en trouve ; **jamais de `makemigrations` en production**).
- [ ] Aucun fichier suivi n'a été modifié sur le serveur (le script s'arrête sinon).
- [ ] Si la version supprime des colonnes : lire le plan (`python manage.py migrate --plan`) avant de confirmer.

### Pendant
- Le script fait une **sauvegarde chiffrée** avant `migrate`. S'il s'arrête, rien n'est à défaire : corriger puis relancer.
- Si `requirements.txt` a changé : installer à la main (`pip install -r requirements.txt` dans l'environnement virtuel de l'hébergeur), puis `./scripts/deployer.sh --sans-pull`.

### Après (2 minutes)
- [ ] `verifier_deploiement.sh` : tout au vert (seuls `security.W005` et `security.W021` sont tolérés ; les activer est interdit, voir plus bas).
- [ ] `python manage.py rapport_base` : « Aucun point bloquant ».
- [ ] Au besoin : une inscription de test (e-mail reçu, lien vers le bon domaine) et « Mot de passe oublié ».
- [ ] Erreur 500 ? La page donne une référence de 8 caractères : `grep -B2 -A40 <RÉFÉRENCE> ~/repositories/amee/logs/amee.log`.
- [ ] Dans les jours suivants : `logs/cron-*.log` vides, page « File d'e-mails » sans échec.

### Retour arrière
1. Restaurer la dernière sauvegarde (`~/amee_backups/`, fichiers `.gpg` : `gpg --decrypt`, puis `psql` pour la base, `tar xzf` pour les fichiers).
2. Revenir au commit précédent (`git checkout <commit>`), redémarrer (`touch tmp/restart.txt`).
Les migrations qui suppriment des colonnes ne se défont que par la sauvegarde.

---

## Partie 1 : premier déploiement ou réinstallation

Ordre à suivre. Les cases se cochent au fil de l'eau.

### 1. Prérequis
- [ ] **Base PostgreSQL** (cPanel > PostgreSQL Databases) : créer la base et l'utilisateur, puis « Add User To Database » avec **ALL PRIVILEGES** (sans cela : « no pg_hba.conf entry »).
- [ ] **Django 5.1.15, PostgreSQL 13 minimum.** LWS fournit PostgreSQL 13 : Django 5.2 en exige 14. Dette connue : Django 5.1 ne reçoit plus de correctifs de sécurité ; dès que PostgreSQL 14 est disponible, repasser à Django 5.2 LTS (changer `requirements.txt`, tester, installer ; aucune migration).
- [ ] Python de l'hébergeur, environnement virtuel, `pip install -r requirements.txt`. Pas d'`uv`. `requirements-dev.txt` ne s'installe jamais en production.
- [ ] Domaine en **HTTPS** valide. Derrière un proxy : `SECURE_PROXY_SSL_HEADER_ENABLED=True`.
- [ ] **SMTP réel testé** (`python manage.py tester_email <adresse>`), SPF et DKIM configurés pour le domaine de `DEFAULT_FROM_EMAIL`. Sans SMTP, aucune inscription n'aboutit.
- [ ] **ffmpeg** disponible (conversion des vidéos) ; sur l'hébergement mutualisé, un seul fil (`VIDEO_THREADS=1`, défaut), sinon « Resource temporarily unavailable ».
- [ ] **Liens Apache** dans la racine du document du domaine (Django ne sert ni statiques ni médias quand `DEBUG=False`) :
  ```bash
  RACINE=~/public_html
  ln -s ~/repositories/amee/staticfiles "$RACINE/static"
  ln -s ~/repositories/amee/media       "$RACINE/media"      # jamais de lien vers private_media
  ```
- [ ] **Permissions Passenger** : `chmod 711 ~ ~/repositories ~/repositories/amee` et `chmod 600 .env` (en cas de « Permission denied (errno=13) » : `namei -l passenger_wsgi.py`).

### 2. `.env` (jamais versionné)
`cp .env.production.example .env && chmod 600 .env`, puis :

| Variable | Valeur |
|---|---|
| `SECRET_KEY` | unique par environnement (la changer invalide sessions et liens en cours) |
| `DEBUG` | `False` |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | domaines du site (`https://…` pour les origines) |
| `SITE_URL` | `https://amee-ml.com` (sinon les liens des e-mails pointent vers `localhost`) |
| `DB_*` | connexion PostgreSQL |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL`, `CONTACT_EMAIL` | SMTP ; réception du formulaire de contact |
| `PRIVATE_MEDIA_ROOT` | `<projet>/private_media` (dossier en `chmod 700`, jamais servi par le serveur web) |
| `BACKUP_DIR`, `BACKUP_RETENTION_JOURS`, `BACKUP_GPG_PASSPHRASE` | sauvegardes hors du dossier du code ; **sans la phrase, rien n'est chiffré** ; la garder aussi hors du serveur |
| `NEWSLETTER_LOT_MAX` | sous le tiers de la limite horaire d'envoi de l'hébergeur (limite 150/h : 35) |
| `FFMPEG_BIN`, `VIDEO_THREADS` | chemin absolu de ffmpeg ; 1 |
| `REDEMARRAGE` | `touch tmp/restart.txt` |
| `CRON_MAILTO` | adresse qui reçoit les erreurs de cron (vide = aucune) |
| `ANTIABUS_PROXY_DE_CONFIANCE` | `False` sauf proxy qui écrase `X-Forwarded-For` |

Deux interdits : **ne pas activer** `SECURE_HSTS_INCLUDE_SUBDOMAINS` ni `SECURE_HSTS_PRELOAD` (aucun sous-domaine prévu ; `preload` est presque irréversible) ; et **jamais de mot de passe en argument de commande sans `HISTCONTROL=ignorespace`** et une espace devant la ligne.

### 3. Reprise de l'ancien site MariaDB (une seule fois)
L'ancien site écrit encore : le mettre en maintenance avant la copie.
```bash
# sur l'ancien serveur (mot de passe saisi au clavier, jamais en argument)
mysqldump --single-transaction --default-character-set=utf8mb4 --skip-comments -u UTILISATEUR -p BASE > amee_$(date +%Y%m%d).sql
tar czf amee_media_$(date +%Y%m%d).tar.gz media
sha256sum amee_*.sql amee_media_*.tar.gz > empreintes.txt     # copier vers ~/reprise/ (hors dépôt), vérifier avec sha256sum -c
# sur le nouveau serveur
scripts/migrer_depuis_mariadb.sh ~/reprise/amee_AAAAMMJJ.sql ~/reprise/amee_media_AAAAMMJJ.tar.gz
```
Le script s'arrête à la première erreur, demande confirmation avant chaque écriture et refuse une base qui contient déjà des comptes. Il migre le schéma, importe (simulation puis réel), rejoue la reprise des données (`reprise_donnees_importees`), extrait les médias, déplace les fichiers privés (**recompression irréversible** des images : l'archive d'origine est la copie de secours), complète les identifiants, génère les miniatures, `collectstatic`, `check --deploy` et `rapport_base`. Vérifier : effectifs identiques à l'ancien site, « Aucun point bloquant ». Supprimer ensuite dump et archive du serveur (données personnelles ; garder une copie chiffrée ailleurs).

Si le rapport signale un Bureau absent : `seed_mandat`, `seed_board_roles`, `seed_members_be --confirmer-production` (adresses de départ en `@amee.com`, **pas** celles des personnes : ne l'utiliser que si les comptes n'existent pas déjà), `seed_board_membership`. Le groupe de gestion vient avec les migrations ; `seed_groupe_gestion --confirmer-production` ne sert que si ses comptes manquent.

### 4. Mise en service
- [ ] `createsuperuser` si aucun SUPERADMIN ; changer le mot de passe.
- [ ] Back-office > Paramètres du site : coordonnées, tarifs, copies des messages de contact, réseaux sociaux, référence APDP (si reçue), durées de conservation.
- [ ] Questions fréquentes : relire les 4 de départ.
- [ ] `scripts/installer_cron.sh` ([cron.md](deploy/cron.md)), puis première sauvegarde manuelle et **test de restauration** sur une base jetable.
- [ ] Redémarrer, `scripts/verifier_deploiement.sh https://domaine`, puis tests à la main : inscription pourvoyeur, mot de passe oublié, connexion Bureau/consultant/membre, un fichier privé refusé sans connexion, formulaire de contact.
- [ ] Bascule du DNS ; ancien site gardé en lecture seule quelques semaines. Avant la bascule rien d'irréversible n'a touché l'ancien site.

### Sauvegardes
À sauvegarder ensemble : base, `PRIVATE_MEDIA_ROOT`, `media/` (données personnelles). `scripts/sauvegarder.sh` produit un dump, deux archives, les chiffre avec `BACKUP_GPG_PASSPHRASE` et purge au-delà de `BACKUP_RETENTION_JOURS` (30). Nécessite `pg_dump` et `gpg`. Cron à 04h00, après les purges.

### Fichiers
| Dossier | Contenu | Servi par |
|---|---|---|
| `media/` | images publiques (articles, galeries, logos) | Apache |
| `PRIVATE_MEDIA_ROOT` | CV, diplômes, photos de profil, pièces de mission, de messagerie et de tickets, propositions, ressources et offres réservées | **seulement** l'application (`/fichiers/…`), après contrôle des droits |

### Pour un environnement de test avec de vraies données
Ne pas y installer le cron de la lettre d'information ni renvoyer d'accès à de vrais comptes : les e-mails partent pour de bon. Supprimer le sous-domaine de test (ou le protéger) quand il n'est plus utile : il contient une copie des données personnelles.

La performance du site public (cache et compression Apache, facultatifs) est dans [deploy/performance.md](deploy/performance.md).
