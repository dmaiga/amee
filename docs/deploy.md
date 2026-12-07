# Déploiement et exploitation

Ce fichier recense les opérations à faire à l'installation, à chaque mise à jour et en tâche planifiée, avec les **attentions** à avoir. Il est tenu à jour avec le code: tout nouvel élément d'exploitation (commande, variable, tâche) s'y ajoute.

Dernière mise à jour: 2026-12-06.

## 1. Prérequis

| Élément | Valeur | Attention |
|---|---|---|
| Python / Django | Django 5.2.20 (LTS), même version qu'en développement | Installer `requirements.txt` dans les deux environnements. Vérifier la version Python disponible sur LWS avant installation. Version retenue par choix du responsable du projet, pas par contrainte de l'hébergeur sur Django lui-même : voir la ligne Base de données ci-dessous. |
| Base de données | **PostgreSQL 14 ou plus** | La version de PostgreSQL disponible chez l'hébergeur retenu est la 13, non supportée par Django 6 et plus : c'est ce qui a motivé de rester sur Django 5.2 plutôt qu'une contrainte générale de l'hébergeur sur la version de Django. Vérifier la version du serveur avant tout déploiement. |
| Dépendances | `pip install -r requirements.txt` | Pas d'`uv` en déploiement. Pillow est requis (compression des images, contrôle des fichiers). `requirements-dev.txt` (Ruff, Vulture) ne s'installe jamais en production. |
| Messagerie | SMTP réel | Sans SMTP, plus d'email de confirmation ni d'accès: aucune inscription ne peut aboutir. Tester l'envoi avant ouverture. |
| Serveur web | HTTPS | Les cookies sont sécurisés quand `DEBUG=False`. |

## 2. Variables d'environnement (`.env`, jamais versionné)

Modèle: `.env.example`. À renseigner en production:

| Variable | Rôle | Attention |
|---|---|---|
| `SECRET_KEY` | Clé secrète | Unique par environnement. La changer invalide les sessions **et** les liens de confirmation en cours. Elle sert aussi à calculer les empreintes du journal anti-abus. |
| `DEBUG` | `False` en production | `True` désactive les protections HTTPS. |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | Domaine(s) du site | `CSRF_TRUSTED_ORIGINS` avec le schéma (`https://...`). |
| `DB_*` | Connexion PostgreSQL | Un mot de passe fort propre à la production. |
| `EMAIL_*`, `DEFAULT_FROM_EMAIL` | SMTP | Le backend console du développement n'envoie rien. |
| `SITE_URL` | Adresse publique (`https://...`) | **Sert à construire les liens des emails** (confirmation, mot de passe). Mal renseignée, les liens pointent vers `localhost`. |
| `PRIVATE_MEDIA_ROOT` | Dossier des fichiers privés | Voir section 5. Hors de `media/`. |
| `SECURE_PROXY_SSL_HEADER_ENABLED` | `True` derrière un proxy HTTPS | Sans lui, la redirection HTTPS peut boucler. |
| `ANTIABUS_PROXY_DE_CONFIANCE` | `True` seulement derrière un proxy qui **écrase** `X-Forwarded-For` | Activé à tort, un robot peut falsifier son adresse IP et contourner les limites. Laisser `False` si le doute existe. |
| `ANTIABUS_*` | Seuils anti-abus | Valeurs par défaut raisonnables (voir `.env.example`). |
| `NEWSLETTER_LOT_MAX` | Envois maximum par passage de la newsletter | À régler selon la limite horaire de l'hébergeur. |
| `CONTACT_EMAIL` | Destinataire du formulaire de contact | Vide: l'email de l'association saisi dans « Paramètres du site ». |

## 3. Première installation

À exécuter dans cet ordre, depuis la racine du projet, avec l'environnement virtuel actif.

```bash
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py createsuperuser          # crée un compte au rôle SUPERADMIN
python manage.py check --deploy
```

**Attentions**
- La production est prévue chez LWS en HTTPS, sans sous-domaines. HSTS sous-domaines et preload restent désactivés sur décision du responsable du projet ; avec `DEBUG=False`, `check --deploy` signale les deux avertissements correspondants (`security.W005` et `security.W021`). Tout autre avertissement est à traiter avant l'ouverture.
- Le dossier `PRIVATE_MEDIA_ROOT` doit exister, être inscriptible par l'application et **ne jamais être servi par le serveur web** (pas d'alias, pas de `location`).
- Le dossier `media/` (images publiques) est servi par le serveur web; `DEBUG=False` ne le sert pas via Django.

### Données de départ (base neuve)

Le dump de production est abandonné: la base est recréée. Pour les membres du Bureau:

```bash
python manage.py seed_mandat
python manage.py seed_board_roles
python manage.py seed_members_be --password "<mot de passe provisoire>"
python manage.py seed_board_membership
```

**Attentions**
- `seed_members_be` **exige `--password`** s'il y a des comptes à créer (il refuse avant d'écrire quoi que ce soit). Si tous les comptes existent déjà, il n'en faut pas: il ne complète alors que l'identifiant membre et ne touche ni au mot de passe ni au reste. **Il n'envoie jamais d'email.**
- Les 19 comptes partagent le mot de passe saisi: ils doivent le changer aussitôt via « Mot de passe oublié ». Ne pas réutiliser un mot de passe réel. Éviter de le laisser dans l'historique du shell (`HISTCONTROL=ignorespace` et une espace devant la commande).
- `seed_mandat` crée « Mandat 2025-2026 » (fin au 31/12/2026) avec un **texte provisoire pour le mot du président**, affiché tel quel sur le site public: le modifier depuis le backoffice avant l'ouverture, et revoir les dates du mandat.
- L'ordre compte: `seed_board_membership` a besoin du mandat, des fonctions et des membres.

### Paramètres du site (coordonnées et tarifs)

À la première visite, le site crée ses paramètres avec les valeurs d'origine (adresse Hamdallaye ACI 2000, 5 000 / 10 000 / 100 000 FCFA). Les vérifier et les ajuster dans le backoffice, menu « Paramètres du site » (rôle Bureau). **Attention :** ils changent l'affichage du site, pas les montants encaissés, que la trésorerie saisit à chaque paiement.

### Comptes pour tester les interfaces (local uniquement)

Les commandes de données fictives `seed_clients`, `seed_missions` et `seed_cms` ont été retirées. Pour ouvrir les interfaces avec des rôles de test, utiliser uniquement en développement local :

```bash
python manage.py seed_comptes_test
```

Le seed refuse de s'exécuter avec `DEBUG=False` ou si la base de données n'est pas hébergée localement. Il n'envoie aucun email et ne crée pas de missions ni de contenu éditorial CMS. Le compte `bureau` reçoit aussi une adhésion et un profil consultant actifs, ainsi qu'une fonction fictive sur le mandat actif, pour vérifier les passages entre les deux espaces. Chaque exécution répare ces données fictives manquantes. Les comptes se connectent avec leur email, et partagent le mot de passe `test1234` :

| Nom d'utilisateur | Email de connexion | Rôle |
|---|---|---|
| `admin` | `admin@example.test` | SUPERADMIN |
| `bureau` | `bureau@example.test` | BUREAU |
| `compta` | `compta@example.test` | COMPTA |
| `membre` | `membre@example.test` | MEMBER |
| `consultant` | `consultant@example.test` | CONSULTANT |
| `client` | `client@example.test` | CLIENT |

Ces comptes et ce mot de passe commun ne doivent jamais être créés ni utilisés en production. Voir le [catalogue central des commandes Django](backoffice/management/README.md) pour la liste complète.

## 4. Mise à jour du code

```bash
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
# puis redémarrer l'application
```

**Attentions**
- Faire une **sauvegarde de la base avant `migrate`**.
- `makemigrations` ne se lance **jamais en production**: les migrations sont versionnées avec le code. Si `python manage.py makemigrations --check --dry-run` signale des changements en développement, les committer avant de déployer.
- Les migrations de données (identifiants consultants, accès des collaborations, confirmation des comptes existants) sont incluses et s'exécutent avec `migrate`.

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

**Attentions**
- La recompression des images **réécrit les fichiers en place** (réduction à 1600 px, retrait des métadonnées): irréversible. Sauvegarder `media/` avant, ou utiliser `--skip-images`.
- Sans effet utile sur une base neuve (rien à déplacer).
- Sauvegarder `PRIVATE_MEDIA_ROOT` comme la base: ce sont des données personnelles.

## 6. Tâches planifiées (cron)

### Purge des inscriptions abandonnées: **quotidienne**

Supprime les comptes jamais confirmés (7 jours), les candidats sans dossier (60 jours) et le journal anti-abus (7 jours).

```cron
# Tous les jours à 03h15
15 3 * * * cd /chemin/vers/amee && .venv/bin/python manage.py purger_inscriptions >> /var/log/amee/purge.log 2>&1
```

**Attentions**
- Utiliser des **chemins absolus** et l'interpréteur de l'environnement virtuel: cron n'a pas le même environnement qu'un terminal.
- La commande lit le `.env` du projet: la lancer depuis la racine (`cd` avant).
- Premier passage en `--dry-run` pour voir ce qui serait supprimé:
  `python manage.py purger_inscriptions --dry-run`.
- Seuils réglables: `--jours-confirmation 7` et `--jours-dossier 60`.
- Elle ne supprime que des comptes **sans paiement ni dossier**. Sans cette tâche, le journal anti-abus grossit sans fin et les comptes jamais confirmés restent en base.
- La suppression d'un compte efface aussi ses fichiers (photo et sa miniature) du disque: un signal générique (`accounts/signals.py`, `post_delete`) supprime tout `FileField`/`ImageField` du compte effacé, pour qu'aucune pièce sensible ne reste orpheline. S'applique à toute suppression de compte, pas seulement à cette commande.
- Créer le dossier de logs et vérifier ses droits; surveiller le fichier (une erreur n'est visible que là).

### Levée des suspensions échues: **quotidienne**

Remet visibles les consultants dont la suspension (1 à 3 mois) est arrivée à terme et les prévient par email. Les suspensions en attente de l'examen du Conseil (niveau 3) ne sont **jamais** levées automatiquement.

```cron
# Tous les jours à 03h30
30 3 * * * cd /chemin/vers/amee && .venv/bin/python manage.py lever_suspensions >> /var/log/amee/suspensions.log 2>&1
```

**Attentions**
- Sans cette tâche, un consultant suspendu le reste après sa date de fin, sauf levée manuelle depuis « Sanctions » dans le backoffice.
- Mêmes précautions que la purge: chemins absolus, `cd` avant la commande, dossier de logs.

### Envoi de la lettre d'information: **hebdomadaire ou mensuel**, au choix du Bureau

Compose une édition avec les articles et offres publics publiés depuis la dernière édition et l'envoie aux abonnés confirmés. **S'il n'y a rien de nouveau, rien n'est envoyé.** Un envoi interrompu ou limité par `--lot` reprend au passage suivant sans doubler personne.

```cron
# Chaque lundi à 09h00
0 9 * * 1 cd /chemin/vers/amee && .venv/bin/python manage.py envoyer_newsletter >> /var/log/amee/newsletter.log 2>&1
```

**Attentions**
- **Limites de l'hébergeur :** les hébergements mutualisés plafonnent les emails par heure (souvent 100 à 500). `NEWSLETTER_LOT_MAX` (100 par défaut) borne chaque passage; avec plus d'abonnés, planifier plusieurs passages dans la journée, le reste part tout seul.
- **Premier passage en `--dry-run`** : montre l'édition et le nombre de destinataires sans envoyer.
- Envoie de vrais emails: ne jamais la lancer sur une base de démonstration reliée à un vrai SMTP.
- **Délivrabilité :** configurer SPF et DKIM pour le domaine de `DEFAULT_FROM_EMAIL`, sinon les envois finissent en courrier indésirable. Chaque email porte l'en-tête de désabonnement en un clic.
- Les abonnements non confirmés au bout de 7 jours sont supprimés par `purger_inscriptions`.
- Droit à l'effacement : le Bureau supprime une adresse depuis « Newsletter » dans le backoffice; l'export CSV ne contient que les abonnés confirmés.

Si l'hébergeur (cPanel) propose « Tâches Cron »: coller la commande ci-dessus avec le chemin absolu de `python` de l'environnement virtuel.

## 7. Commandes de maintenance

| Commande | Usage | Attention |
|---|---|---|
| `corriger_ids_membres [--dry-run]` | Attribue `MEM-AAAA-NNN` aux membres sans identifiant | Idempotente. Toujours commencer par `--dry-run`. N'envoie aucun email. N'attribue rien aux candidats en attente. |
| `fichiers_prives [--dry-run]` | Voir section 5 | Recompression irréversible. |
| `purger_inscriptions [--dry-run]` | Voir section 6 | À planifier. |
| `lever_suspensions` | Voir section 6 | À planifier. |
| `envoyer_newsletter [--dry-run] [--lot N] [--sujet ...]` | Voir section 6 | À planifier; envoie de vrais emails; limites de l'hébergeur. |

## 8. Après chaque déploiement: vérifications

1. `python manage.py check --deploy` sans nouvel avertissement.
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

Si `BACKUP_GPG_PASSPHRASE` est définie dans `.env`, chaque fichier produit est chiffré (`gpg --symmetric`, AES256) et la version en clair est supprimée. **Sans cette variable, rien n'est chiffré** : le script l'écrit explicitement dans sa sortie, à ne jamais laisser ainsi en production (données personnelles en clair sur le disque). Purge ensuite les fichiers de plus de `BACKUP_RETENTION_JOURS` (défaut 30, `0` désactive la purge) dans `BACKUP_DIR`.

```bash
scripts/sauvegarder.sh
```

**Attentions**
- Nécessite `pg_dump` (fourni avec PostgreSQL) et, pour le chiffrement, `gpg` sur le serveur.
- Lit `.env` ligne à ligne pour les variables dont il a besoin (`DB_*`, `PRIVATE_MEDIA_ROOT`, `BACKUP_*`): ne le source jamais tel quel, certaines valeurs (ex. `DEFAULT_FROM_EMAIL`) ne sont pas sourçables sans erreur en bash.
- `BACKUP_DIR` est créé avec les droits `700`; le choisir **hors** de `media/`, `PRIVATE_MEDIA_ROOT` et du dépôt (jamais servi par le serveur web, jamais commité — `backups/` est dans `.gitignore`).
- Tester une restauration du dump et des archives avant l'ouverture, et après toute modification du script.

**Cron, quotidien, après les autres tâches planifiées** (section 6) :

```cron
# Tous les jours à 04h00
0 4 * * * cd /chemin/vers/amee && ./scripts/sauvegarder.sh >> /var/log/amee/sauvegarde.log 2>&1
```

Comme pour les autres tâches planifiées: chemins absolus, dossier de logs créé au préalable, à surveiller (une erreur n'est visible que là).
