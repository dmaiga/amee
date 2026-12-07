# Registre des risques

> **Liste de travail courante :** [suivi-ecarts-restants.md](suivi-ecarts-restants.md). Retirer une tâche du suivi dès qu'elle est réalisée, vérifiée et validée lorsque ta décision est requise.

> **Mise a jour du 2026-12-04 — environnement de developpement.** Le dump MariaDB et l'archive de medias de production de `input/` ont ete importes dans la base PostgreSQL locale migree et dans `media/` / `private_media/`. Les 70 transactions validees ont ete marquees appliquees, comme le prevoit la migration de rattrapage. Le schema du dump est ancien : les colonnes nouvelles absentes gardent leurs valeurs par defaut. La decision du 2026-11-02 d'abandonner le dump pour la *future production* ne regle pas cet usage local. Le risque R03 est accepte pour cet usage local avec les fichiers ignores par Git ; R13 reste a surveiller pour les ecarts de donnees et les references de fichiers.

## Etat courant et ordre de reprise (2026-12-07)

Les descriptions du tableau ci-dessous exposent le risque **au moment de son identification**. Sa colonne Statut est actualisee d'apres les suivis des phases 1 a 4 et les fichiers du depot. « Partiel » signifie que le correctif principal existe mais qu'une decision, une documentation ou un controle reste a faire. Les scores P x I sont ceux de l'audit initial ; ils ne mesurent pas le risque residuel.

1. **R17 — reglement du roster : traite.** Le texte a ete valide par le responsable du projet le 2026-12-04, dans sa version `2026-12-04.1`. La case obligatoire est non cochee, la date et la version sont enregistrees ; le choix facultatif de montrer l'identite reste non precoche. Le recepisse APDP est encore en cours d'obtention.
2. **R01/R07 — droits : traites.** La matrice adaptee et confirmee par le responsable le 2026-12-04 ouvre les autres espaces du backoffice a COMPTA ; seuls COMPTA et SUPERADMIN accedent a la tresorerie. `docs/backoffice.md` et les tests de permissions sont alignes.
3. **Confidentialite et publication.** Le responsable du projet a retire la relecture prealable des resumes. Le profil est reserve aux pourvoyeurs connectes et actifs ; le nom et la photo restent facultatifs et non coches par defaut. Les informations de contact ne sont partagees qu'apres acceptation du consultant. L'email du representant d'un bureau d'etudes a ete retire de la fiche publique, qui renvoie vers la boite de l'association. Fournir au Bureau une vue des demandes de mise en contact et des abus.
4. **R09 et comptes : partiels.** Ajouter un renvoi dedie des emails d'acces, supprimer le message d'inscription qui revele qu'un email existe, puis verifier les taches planifiees chez LWS. R16 est clos : HTTPS en production, aucun sous-domaine prevu ; HSTS sous-domaines et preload ne sont pas actives.
5. **P2/P3 et dette restante.** Miniatures, brouillons contenant des pieces sensibles, affichage et performance des galeries, et R15. Les dates d'affiliation importees restent non verifiees ; le Bureau et COMPTA peuvent les corriger lorsqu'ils disposent de la vraie date. Ajouter des tests cibles a chaque correction (R11).

La base importee sert de contexte local ; la verification de son integrite et de ses fichiers se fera a la fin du chantier. Les corrections de l'audit ne doivent pas modifier ses donnees metier. Conserver les sources dans `input/` pour comparer l'etat final. La base contient des donnees personnelles reelles : `input/`, `media/`, `private_media/` et `.env` restent hors Git (R03). R13 concerne seulement la compatibilite de cet import local ; il ne reouvre pas la decision de recreer la future base de production.

Date initiale : 2026-11-01. Statuts actualises le 2026-12-04.
Sources: `dette-technique.md`, `ecarts-docs-code.md`, `ecarts-cdc-roster.md`, `decisions-ecarts-roster.md`, import du dump de production.

## Methode

- **Probabilite (P)** et **Impact (I)** sur 3 niveaux: 1 faible, 2 moyen, 3 eleve.
- **Score** = P x I. Niveau: 1-2 faible, 3-4 moyen, 6-9 eleve.
- **Contexte actuel**: la plateforme n'est pas exploitee. La probabilite est evaluee pour une mise en production avec le code actuel, pas pour aujourd'hui. Les risques "bloquants avant mise en production" sont marques **MEP**.
- **Statut**: Ouvert, Partiel, Traite, Accepte. Les lignes Traite peuvent garder un reliquat documentaire indique dans le suivi.
- **Echeance**: a renseigner pendant la revue. Les priorites ci-dessous sont des propositions, pas des decisions.

## Tableau

| ID | Risque | Categorie | P | I | Score | Mitigation | MEP | Statut |
|---|---|---|---|---|---|---|---|---|
| R01 | Le backoffice est accessible sans controle de role: anonyme sur galeries, mandats et fonctions (creation, modification, suppression); tout compte connecte (dont `CLIENT`) sur tresorerie, membres, roster, clients et CMS. | Securite | 3 | 3 | 9 | Controle de role commun a tout le backoffice (BUREAU, COMPTA, SUPERADMIN), tests de permissions. | Oui | Traite |
| R02 | Mot de passe `changeMe` en dur: action admin "reinitialiser le mot de passe" et seed clients. Mot de passe identique et connu pour tous les comptes reinitialises. | Securite | 3 | 3 | 9 | Mot de passe aleatoire envoye par email ou lien de reinitialisation Django. | Oui | Traite |
| R03 | Donnees personnelles de production sur le poste de dev: dump (27 utilisateurs, hashes de mots de passe, notifications), CV, diplomes et avatars dans `media/`. Une fuite par commit ou partage exposerait des donnees d'experts. | Donnees personnelles | 2 | 3 | 6 | `input/`, `media/`, `private_media/`, `.env` ignores par git ; usage local seulement. Anonymiser avant tout partage. | Non | Accepte (local) |
| R04 | Un utilisateur desactive ou un consultant suspendu peut conserver une visibilite incoherente: la suspension n'a ni date de fin ni levee, `est_disponible` n'est jamais remis a `True`. | Metier | 2 | 2 | 4 | Implementer duree de suspension et levee (decision: ecart a corriger). | Non | Traite |
| R05 | Moteur d'adhesion non declenche automatiquement: valider une transaction depuis l'admin Django ne cree ni membre ni adhesion. Ecritures comptables sans effet metier. | Metier / Finance | 2 | 3 | 6 | Un seul point d'entree pour valider une transaction, appele par l'admin et le backoffice. | Oui | Traite |
| R06 | La validation d'un candidat roster ne verifie pas le paiement enregistre par la tresorerie (regle decidee: paiement obligatoire avant validation). | Metier / Finance | 3 | 2 | 6 | Verifier l'adhesion et la cotisation valides avant `valider()`. | Oui | Traite |
| R07 | Roles incoherents: `SECRETARIAT` et `ADMIN` testes dans le code mais absents de `ROLE_CHOICES`; les droits reels ne correspondent a aucune matrice. | Securite | 3 | 2 | 6 | Definir la matrice role -> ecrans et aligner `ROLE_CHOICES`, decorateurs et docs. | Oui | Traite |
| R08 | XSS: `article.contenu|safe` dans le portail membres. Un redacteur peut injecter du HTML malveillant lu par les membres. | Securite | 2 | 2 | 4 | Assainir le HTML a l'enregistrement (liste blanche) ou retirer `|safe`. | Oui | Traite |
| R09 | `fail_silently=True` sur les emails d'acces et de validation: un compte est cree sans que l'utilisateur recoive son acces, sans alerte. L'URL de connexion dans l'email est en dur. | Fiabilite | 2 | 2 | 4 | Journaliser les erreurs, tentative de renvoi, URL construite a partir des reglages. | Non | Partiel |
| R10 | Bugs avec effet utilisateur: filtre de localisation des experts (`FieldError`), page "Mon adhesion" qui affiche toujours "INACTIF". | Qualite | 3 | 2 | 6 | Corriger (`public_profile` retire, `adhesion` -> `membership`) avec tests. | Oui | Traite |
| R11 | Couverture de tests tres faible (3 tests): une regression sur le roster, les missions, les interactions, la qualite ou les permissions passerait inapercue. | Qualite | 3 | 2 | 6 | Tests de permissions et de parcours metier, a ecrire avec chaque correction. | Non | Partiel |
| R12 | Fichiers volumineux (`backoffice/web_views.py` et `portals/views.py`) qui ralentissaient les corrections. Les vues sont réparties par domaine; les anciens imports et alias de routes utiles sont conservés. Le chemin de paiement avec identifiant d'organisation, auparavant cassé, redirige vers le formulaire fonctionnel. Les décorateurs dupliqués ont été retirés. | Maintenabilite | 3 | 1 | 3 | Revue des routes et des deux modules backoffice volumineux achevée. Les règles de trésorerie sont déjà dans `tresorerie/services.py` et les règles roster dans les modèles; le reste est de l'orchestration propre aux vues, sans extraction de service justifiée. Tests de routes et backoffice ciblés passants. | Non | Traite |
| R13 | Migration future des donnees de production: le schema de production a ete modifie a la main et contient des colonnes absentes du code (`justificatif`, `recommandation_manuelle`, `date_fin_suspension`, `titre_fr/en`). Une migration mal cadree perdrait des donnees. | Donnees | 2 | 3 | 6 | Decider quels champs reintegrer au modele avant l'import. Le script d'import par intersection de colonnes existe. Garder le dump complet. | Non | Partiel |
| R14 | Les migrations Django n'existaient pas dans le depot: aucun historique du schema. Les `0001_initial` sont maintenant generees pour le code actuel, mais pas encore commitees. | Deploiement | 2 | 3 | 6 | Commiter les migrations. Toute evolution de modele passe par une nouvelle migration. | Oui | Traite |
| R15 | Compatibilite Django 5.2: le code a ete ecrit sous Django 6, seuls 3 tests le valident sous 5.2. Des ecarts de comportement peuvent apparaitre hors des chemins testes. | Technique | 2 | 2 | 4 | Parcourir les ecrans principaux et ajouter des tests de rendu. | Non | Ouvert |
| R16 | Reglages de securite de deploiement incomplets (`check --deploy`: cookies securises, HSTS, SSL). | Securite | 2 | 2 | 4 | Production HTTPS chez LWS, sans sous-domaines ; HSTS sous-domaines/preload desactives sur decision du responsable. | Oui | Traite |
| R17 | Consentement de publication coche par defaut et absence de texte du reglement accepte : exposition des donnees personnelles. | Donnees / APDP | 2 | 2 | 4 | Choix facultatif non precoche ; reglement valide le 2026-12-04, acceptation obligatoire horodatee et versionnee. | Oui | Traite |
| R18 | Edition d'un profil valide remet le statut a `SOUMIS`: un consultant valide perd sa visibilite en changeant sa disponibilite. | Metier | 3 | 2 | 6 | Separer profil personnel et profil roster, revalidation limitee aux champs du formulaire d'integration. | Non | Traite |
| R19 | Mot de passe de la base de dev (`amee`) trivial et `.env` local. Sans risque en local, dangereux s'il est reutilise ailleurs. | Securite | 1 | 2 | 2 | Un secret fort par environnement; `.env.example` sans valeur sensible. | Non | Accepte |
| R20 | Sanctions non implementees (duree, compteur sur 12 mois, effet du niveau 3): les incidents confirmes n'ont pas de consequence reelle au-dela de la surveillance ou de la suspension sans fin. | Metier | 2 | 2 | 4 | Implementer selon la decision (ecart a corriger, interface plus tard). | Non | Traite |

## Synthese

**Statuts actuels :** 14 traites (R01, R02, R04, R05, R06, R07, R08, R10, R12, R14, R16, R17, R18, R20), 3 partiels (R09, R11, R13), 1 ouvert (R15), 2 acceptes (R03 en local, R19). Les scores du tableau suivant sont ceux de l'audit initial.

**Revue R12 du 2026-12-07.** Les URL et noms existants sont conservés, y compris `espace/articke/`, les deux chemins historiques `backoffice/backoffice/tresorerie/paiement-bureau/`, les anciens chemins courts de galerie et les deux formes de `client_feedback`. L'absence d'usage dans le dépôt ne prouve pas l'absence de liens externes. Le chemin nommé `bo_paiement_bureau_org` passait un argument à une vue qui ne l'acceptait pas, déjà dans le commit parent; il redirige désormais vers le formulaire sans identifiant. Les deux tests de renvoi d'accès ciblaient l'ancien module pour leur simulation d'email; leur cible a été actualisée après le déplacement de la vue.

La suite complète lancée sur `98b5ed4` dans l'environnement local a donné 285 réussites, 31 échecs et 39 erreurs; le commit parent donne 306 réussites et 46 échecs. Ces chiffres ne reproduisent pas le relevé antérieur de 329 réussites et 26 échecs, qui ne dispose pas ici d'un rapport détaillé comparable. Les causes majeures déjà présentes au parent étaient la requête `SELECT FOR UPDATE` avec jointure nullable dans `tresorerie/services.py` et les sanctions qui appellent une transition sur `User` avec le nom de champ par défaut (`statut`) au lieu de `statut_qualite`; les 39 erreurs venaient surtout de la première cause dans la fixture `membre_actif`. Les deux échecs de tests dus aux anciens chemins de simulation d'email sont corrigés. Ces défauts métier et la suite globale restent suivis dans R11; ils ne sont pas imputés au découpage des vues. Les tests ciblés des routes et du backoffice passent.

**Suivi du 2026-12-07 (hors R12).** Les deux causes ci-dessus sont corrigées : `valider_transaction` ne verrouille plus la ligne avec un `select_related` sur `operation` (FK nullable, inutilisé dans cette fonction) ; les trois appels de `quality_control/sanctions.py` qui transitionnaient le statut qualité du consultant passent maintenant `field_name="statut_qualite"`. La suite complète est passée de 285 réussites/31 échecs/39 erreurs à 349 réussites/6 échecs/0 erreur, puis les 6 échecs restants ont aussi été corrigés (suite complète verte, 355/355) :
- `valider_transaction` et la branche ADHESION de `_appliquer_effets` rebindaient la variable verrouillée au lieu de rafraîchir l'objet transmis par l'appelant (`transaction`/`user`) : l'appelant ne voyait jamais les champs mis à jour (`membre`, `id_membre_association`). Remplacé par `refresh_from_db()` sur le même objet.
- Le test d'écriture directe d'une transaction via l'admin contredisait une décision de sécurité de la phase 2 (`has_add_permission` renvoie `False` : toute écriture passe par le service). Le test est corrigé pour vérifier le blocage (403) au lieu de l'ancien comportement.
- `seed_members_be` exigeait un super administrateur dès la formalisation du cycle d'éligibilité (`5fd1b65`) sans que les tests en créent un ; corrigé côté tests. Le même constat a aussi révélé que la commande ne complétait aucun identifiant membre manquant sur un compte déjà présent : ajouté, sans toucher au reste du compte existant (mot de passe, rôle). La création d'un nouveau membre par le seed ne passait pas `email_payeur`, exigé par `Transaction.save()` pour une adhésion individuelle : ajouté.
- Le test d'adhésion du candidat attendait un email envoyé via `transaction.on_commit`, qui ne se déclenche pas sous le `db` par défaut de pytest-django (transaction englobante jamais commitée). Corrigé avec `django_capture_on_commit_callbacks`.

Ces corrections restent hors R12 (découpage des vues) ; elles ferment la dette de tests décrite dans R11 pour les zones concernées (trésorerie, sanctions, seed BE, inscription).

| Niveau | Nombre | Risques |
|---|---|---|
| Eleve (6-9) | 11 | R01, R02, R03, R05, R06, R07, R10, R11, R13, R14, R18 |
| Moyen (3-4) | 8 | R04, R08, R09, R12, R15, R16, R17, R20 |
| Faible (1-2) | 1 | R19 |

Risques initialement bloquants avant mise en production (MEP) : R01, R02, R05, R06, R07, R08, R10, R14, R16, R17. Tous ont un correctif ou une decision de configuration ; la reception du recepisse APDP et la verification des taches planifiees restent dans le suivi courant.

## Note sur les priorites

R01 avait le score initial le plus haut. Le controle de role est implemente et la matrice a ete validee par le responsable du projet.

## Points a trancher a la revue

- Echeance et responsable pour les risques ouverts ou partiels.
- Validation par le responsable du projet de la portee du reglement et des regles de partage des donnees personnelles.
- Usage local uniquement du dump reel ; jeu anonymise a prevoir avant tout partage de l'environnement (R03).
- Controle final de l'integrite des donnees et des fichiers importes (R13), sans reouvrir la decision concernant la future production.

## Suivi - phase 1 (2026-11-02)

Traités dans le code (non commités), avec tests dans `amee/test_securite.py`:

| Risque | Ce qui a été fait | Reste |
|---|---|---|
| R01 | `amee/access.py`: matrice rôle -> espace (`tresorerie` SUPERADMIN/COMPTA; autres espaces SUPERADMIN/BUREAU/COMPTA). Décorateur `area_required` sur les vues du backoffice: anonyme -> connexion, mauvais rôle -> 403. Matrice adaptee et validee le 2026-12-04. | - |
| R02 | Plus de `changeMe`: lien de définition du mot de passe par email (admin, seed, validation client, adhésion). | - |
| R07 | `SECRETARIAT` et `ADMIN` retirés du code. | Mettre à jour `docs/backoffice.md`. |
| R08 | `\|safe` retiré sur `article.contenu`. | - |
| R09 | `fail_silently` supprimé; échecs journalisés (logger `amee`) et signalés à l'écran; lien de connexion construit depuis `SITE_URL`. | Bouton de renvoi dédié. |
| R16 | Réglages `DEBUG=False` (cookies, SSL, HSTS 30 j). Production HTTPS chez LWS, sans sous-domaines selon decision du responsable ; HSTS sous-domaines et preload restent desactives. | - |
| Fichiers | Validation par signature, taille unique, compression Pillow (1600 px, 800 px pour les photos et logos, EXIF/GPS retirés), noms opaques. Fichiers à données personnelles dans `PRIVATE_MEDIA_ROOT`, servis par `/fichiers/...` après contrôle des droits. | Miniatures, antivirus, expiration des brouillons. |

À faire au déploiement: `python manage.py migrate`, puis `python manage.py fichiers_prives` (déplace les fichiers privés de `media/`, recompresse les images). Le serveur web ne doit jamais exposer `PRIVATE_MEDIA_ROOT`.

## Suivi - phase 2 (2026-11-02)

| Risque | Ce qui a été fait | Reste |
|---|---|---|
| R05 | `appliquer_transaction` est le seul point d'entrée des effets métier. Elle refuse un brouillon, est idempotente (champ `Transaction.appliquee_le`, les transactions existantes sont marquées appliquées par la migration) et verrouille la ligne. `valider_transaction` passe de brouillon à validée et applique. L'admin Django l'utilise (action « Valider », enregistrement direct en « validée »); l'annulation ne touche plus que les brouillons. Le second `TresorerieService` (backoffice) est supprimé au profit de celui de `tresorerie/services.py`. | Réécrire la section adhésion de `docs/workflow.md`. |
| R06 | `ConsultantProfile.valider` refuse sans adhésion enregistrée (identifiant membre) et sans cotisation à jour. Le backoffice et l'admin affichent le motif; le bouton « Approuver » est désactivé avec l'explication. | - |
| R10 | Filtre de localisation des experts: pays de résidence ou expérience géographique (plus de `FieldError`). Page « Mon adhésion »: lit `membership`. | - |
| Admin | Le formulaire d'ajout d'une transaction était inutilisable (`cree_par` obligatoire): il est maintenant renseigné automatiquement. | - |

## Decisions du 2026-11-02 (fin de phase 2)

- **Base de donnees**: PostgreSQL en production (le code y est deja). Verifier que la version du serveur est au moins 14, minimum supporte par Django 5.2.
- **R03 et R13 (dump de production)**: sans objet. Le dump sera supprime et la base recreee a neuf; les commandes `seed_members_be --password` et `corriger_ids_membres` servent a repartir proprement. Aucune colonne de production a reintegrer.
- **Identifiant consultant**: `CON-AAAA-NNN`, sur le modele de `MEM-AAAA-NNN`, genere a la validation roster.
- **Adresse de l'association**: Hamdallaye ACI 2000.

## Suivi - phase 3 (2026-11-02)

| Risque / point | Ce qui a ete fait | Reste |
|---|---|---|
| R17 | `consentement_publication` supprime. Case « J'ai lu et j'accepte le reglement du roster » obligatoire, horodatee (`reglement_accepte_le`) et versionnee (`reglement_version_acceptee`). Texte valide le 2026-12-04. | - |
| R18 | Seuls les champs du formulaire d'integration au roster declenchent une revalidation. Un profil valide enregistre sans changement reste valide; s'il change, il repasse en `SOUMIS`, le consultant est prevenu avant (encart) et apres (message). La disponibilite (`statut_professionnel`, `est_disponible`) se change a part, sans revalidation. | Profil personnel (photo, telephone...): deja libre via `edit_profile`. |
| Identifiant | `CON-AAAA-NNN` attribue a la premiere validation, jamais change ni reutilise; migration de rattrapage pour les profils deja valides; affiche au consultant et au Bureau, jamais en public. | - |
| Recommande | `User.est_recommande_amee` (calcul sur 5 feedbacks) supprime. `ConsultantProfile.recommande_amee` pose a la main par le Bureau (bouton dans la fiche roster, profils valides seulement); filtre « Recommandes » cote pourvoyeurs d'emploi. | Liste « actifs et sollicites » du Bureau (contenu a definir plus tard). |
| Roster public | `/web/roster/`: profils valides, disponibles, adhesion active, sans sanction; ni nom, ni identifiant, ni photo, ni contact; recherche et filtre « recommandes ». `/web/roster/<id>/`: reserve aux comptes connectes et actifs, sans coordonnees ni LinkedIn; le contact passe par la demande de la plateforme (pourvoyeurs d'emploi). Lien dans le menu et le pied de page. | `?next=` de la connexion est ignore (phase 4). |
| Divers | Le tableau de bord roster du membre renvoyait vers des routes inexistantes (`roster_postuler`, `roster_edit_profile`): corrige. `roster/tests.py` recree (19 tests). | - |

## Suivi - phase 3 bis (2026-11-02)

Cloisonnement pourvoyeur / consultant retire progressivement (voir `a-traiter-backend.md`, 7 ter): demande de mise en contact acceptee par le consultant (nom, photo, email, telephone, LinkedIn, CV public), publication facultative du nom et de la photo sur le site public, fenetre d'acceptation explicite, acces retirable. Fuites corrigees: nom visible dans la liste experts du pourvoyeur et dans le titre de la fiche; CV public livre a tout pourvoyeur. Tests: `interactions/tests.py` (13).

## Suivi - phase 4, lot inscriptions (2026-11-02)

Regle unique pour les deux formulaires (pourvoyeur d'emploi et candidat a l'adhesion): controle anti-abus, puis email de confirmation envoye seulement aux inscriptions saines; le compte reste inactif jusqu'a la confirmation.

| Point | Ce qui a ete fait |
|---|---|
| Anti-abus (`amee/antiabus.py`) | Champ piege invisible, jeton signe portant l'heure d'affichage (delai minimal de 3 s, valable 24 h), limites par IP (5/heure) et par email (3/jour), journal `Tentative` sans donnee en clair (empreintes). Une soumission ecartee recoit la meme reponse qu'une soumission saine, sans compte ni email, et ne vide pas le brouillon. Reglages `ANTIABUS_*` dans l'environnement; l'en-tete `X-Forwarded-For` n'est lu que derriere un proxy de confiance. |
| Confirmation (`amee/inscription.py`) | Lien signe, a usage unique, valable 7 jours, qui confirme l'adresse **et** fait choisir le mot de passe, puis connecte. Renvoi possible (`/inscription/renvoyer/`), reponse identique que le compte existe ou non. |
| Pourvoyeur d'emploi | Filtre par domaine (gmail, yahoo...) supprime: l'email confirme valide et ouvre l'espace, sans le Bureau. Nouveau statut `EMAIL_A_CONFIRMER`. Le Bureau peut suspendre et reactiver (`SUSPENDU`). |
| Candidat a l'adhesion | Formulaire public sans document: nom, prenom, email, telephone, pays (facultatif), case d'acceptation des donnees (horodatee). Apres confirmation: espace limite `/candidature/` pour l'eligibilite et les pieces (verification de signature, stockage prive), puis suivi de l'examen. Aucune piece stockee avant la confirmation. Etapes derivees par `User.etape_inscription`. |
| Paiement de l'adhesion | Un candidat qui a choisi son mot de passe ne le voit plus ecrase par un mot de passe aleatoire; il recoit un email sans lien de mot de passe. |
| Connexion | `?next=` suivi (redirection interne seulement), echecs limites (8 par email et 24 par IP sur 15 min, erreur 429). Le detail du roster renvoie vers la connexion puis revient a la page. |
| Purge | `python manage.py purger_inscriptions [--dry-run]`: comptes jamais confirmes (7 jours), candidats sans dossier (60 jours), journal anti-abus (7 jours). A planifier chaque jour. |

**Reste dans la phase 4**: eligibilite et diplomes (options 1 et 2), sanctions, resume des feedbacks, formulaire de contact (expediteur, validation, anti-robot: reutiliser `antiabus` et `Tentative` kind `contact`), newsletter, coordonnees et frais d'adhesion hors du code, types d'articles, offres sans date limite, rappels de mise a jour du profil, limitation des demandes de reinitialisation du mot de passe, enumeration des comptes par le message « un compte existe deja » (P3), cache partage inutile (le journal est en base).

## Suivi - phase 4, lot eligibilite et diplomes (2026-11-02)

| Point du cahier des charges | Ce qui a ete fait |
|---|---|
| Diplomes, options 1 et 2 | Le formulaire d'integration au roster collecte maintenant: niveau, domaine et annee du diplome principal, case « en environnement, social ou connexe », autre diplome pertinent et son annee, annees d'experience (obligatoire). Annees controlees (1950 a l'annee en cours). Pre-rempli depuis ce que le candidat a declare a l'adhesion. |
| Calcul d'eligibilite (`roster/eligibilite.py`) | **Option 1**: licence ou plus en environnement + 2 ans. **Option 2**: 5 ans d'experience avec un autre diplome (soumis au Conseil). Sinon non eligible, avec l'explication de ce qui manque. C'est une aide a la decision, affichee au Bureau; elle ne decide rien. |
| Decision a 4 issues | `eligibilite_decision`: eligible option 1, eligible option 2, soumis au Conseil, non eligible (+ non evaluee). Le Bureau decide depuis la fiche roster; commentaire obligatoire pour « soumis au Conseil » et « non eligible ». Historique complet (`DecisionEligibilite`: date, decision, commentaire, auteur, resultat du calcul). |
| Conseil | Reste **hors systeme** (decision de principe): seule sa trace (date, decision, commentaire) est gardee. |
| Effet sur la validation | `valider()` exige une decision « eligible » (option 1 ou 2) **et** le paiement enregistre. « Non eligible » refuse la candidature avec le commentaire comme motif. |
| Modification des diplomes | Changer un diplome ou l'experience remet la decision a « non evaluee » et le profil en validation; changer autre chose (titre, etc.) conserve la decision. |
| Consultant | Voit sur son tableau de bord que son dossier est « soumis au Conseil » ou que son eligibilite est confirmee. |

**Reste de l'ecart « structure d'inscription »** (decision du 2026-11-01): niveau CECRL des langues, mots-cles d'expertise standardises, email et telephone professionnels avec indicatif pays. Les pieces (diplome, attestations d'experience) restent celles du dossier d'adhesion (diplome) et du CV; pas de fichier d'attestation d'experience supplementaire.

Les profils deja valides avant ce lot n'ont pas de decision d'eligibilite: elle ne sera demandee que s'ils repassent en validation.

## Suivi - phase 4, contact, parametres, offres, sanctions (2026-11-02)

| Point | Ce qui a ete fait |
|---|---|
| Formulaire de contact | Validation serveur (`ContactForm`), anti-abus partage avec les inscriptions, envoi depuis l'adresse de l'association (`reply_to` = visiteur), objet nettoye contre l'injection d'en-tetes, destinataire configurable (`CONTACT_EMAIL` ou parametres du site), panne d'envoi signalee sans perdre la saisie. |
| Coordonnees et tarifs | Modele `ParametresAssociation` (adresse, telephone, email, LinkedIn, recepisse, date de creation, frais d'adhesion, cotisations), modifiable par le Bureau dans « Parametres du site »; le site (pied de page, contact, FAQ, page adhesion, presentation) les lit. Les pages d'erreur s'affichent meme si la base est indisponible. |
| Offres sans date limite | Affichees apres les offres datees (qui restent triees par echeance) sur l'accueil, les publications et la fiche. |
| Types d'articles | `WEBINAIRE` et `CAMPAGNE` declares. |
| Sanctions | Niveau calcule automatiquement par le compteur de 12 mois (1 avertissement/surveillance, 2 suspension de 1 a 3 mois avec date de fin, 3 suspension jusqu'a l'examen du Conseil). Le consultant est prevenu (notification et email) et voit sa situation dans son espace. Levee des suspensions echues par `lever_suspensions` (cron) ou a la main. Decision du Conseil (bannissement ou reintegration sous surveillance), mediation et formation: **hors systeme**, trace (date, decision, commentaire) dans « Sanctions ». Un suspendu redevient visible a la levee (`NORMAL`); apres un non-bannissement du Conseil, `SURVEILLANCE`. |
| Resume des evaluations | Page « Mes evaluations » du consultant: note moyenne, repartition, part de missions sans incident et commentaires tires au hasard, **a partir de 10 evaluations seulement** (en dessous, aucun detail pour ne pas reconnaitre un pourvoyeur). Aucun nom, mission ni date. |
| Rappels de mise a jour | Supprimés selon l’arbitrage du 06/12/2026: le consultant tient librement son profil à jour après validation initiale; le Bureau voit les changements et peut demander un réexamen motivé. |

## Suivi - phase 4, structure d'inscription du roster et newsletter (2026-11-02)

| Point | Ce qui a ete fait |
|---|---|
| Langues | Niveau CECRL (langue maternelle, C2 a A1) pour francais, anglais, bambara, arabe, portugais, espagnol et une autre langue; le texte lisible (« Francais (langue maternelle), Anglais (B2) ») est regenere. Au moins une langue obligatoire. |
| Mots-cles d'expertise | Liste standardisee de 20 mots-cles (`roster/referentiel.py`, **a valider avec le Bureau**), 10 au plus, plus un champ « autres domaines » hors liste. Le texte des domaines est regenere (recherche et affichage inchanges). |
| Contacts professionnels | Email et telephone professionnels, telephone avec indicatif obligatoire (normalise en `+22370000000`). Partages seulement apres acceptation d'une mise en contact; les modifier ne remet pas le profil en validation. |
| Newsletter | Abonnement avec **double confirmation** (lien par email), desabonnement par lien secret dans chaque envoi (page de confirmation + en-tete « un clic » des messageries), reponse identique que l'adresse existe ou non, anti-abus partage, information sur le traitement des donnees sous le formulaire. Envoi par **edition** (articles et offres publics depuis la derniere edition; rien de nouveau, rien envoye) via `envoyer_newsletter`, par lots, avec reprise sans doublon. Suivi du Bureau: liste, filtre, export CSV des confirmes, desabonnement manuel, suppression definitive. Abonnements jamais confirmes purges apres 7 jours. |

**Reste dans la phase 4** (les demandes de reinitialisation du mot de passe sont desormais limitees par IP et par email, sans changer la reponse affichee): message « un compte existe deja » (devine les adresses inscrites, P3); vue du Bureau sur les demandes de mise en contact; texte du reglement du roster; relecture du resume public avant publication; mise en forme HTML des emails de la newsletter (texte brut aujourd'hui); les profils valides avant la structure d'inscription repasseront en validation a leur premier enregistrement (mots-cles et langues vides a l'origine; sans objet sur une base neuve).

## Suivi - retrait du Roster de la vitrine (2026-12-04)

La liste et la fiche publiques du Roster ont été retirées du site vitrine après revue de leur utilité pour un visiteur anonyme. Le parcours de recherche et de mise en contact reste dans l'espace pourvoyeur. Les anciennes adresses redirigent selon le rôle du compte. Le nom et la photo ne sont montrés aux pourvoyeurs connectés que si le consultant l'a choisi ; la photo n'est plus livrée à un visiteur anonyme sur cette base. Les descriptions précédentes du « Roster public » restent un historique, pas l'état actuel.
