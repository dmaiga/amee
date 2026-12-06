# A traiter cote backend

> **Liste de travail courante :** [suivi-ecarts-restants.md](suivi-ecarts-restants.md). Elle ne contient que les tâches ouvertes, par priorité ; les sections ci-dessous restent l'historique de l'audit.

## Point de depart actualise (2026-12-04)

**Audit actualise.** Le tableau de `registre-risques.md` porte maintenant les statuts courants. Les sections datees ci-dessous conservent l'historique des ecarts et des decisions ; la liste suivante fait foi pour la reprise.

1. **Reglement du roster (R17, traite).** Le responsable du projet a valide le texte le 2026-12-04. La version definitive est publiee ; la case obligatoire est non precoche, la date et la version acceptees sont enregistrees. Le choix facultatif de montrer l'identite reste non precoche.
2. **Visibilite du roster.** Aucune relecture prealable par le Bureau. Le profil est visible seulement aux comptes connectes eligibles ; le partage des informations de contact depend de l'acceptation du consultant. La liste et la fiche utilisent le meme filtre d'adhesion et de sanction.
3. **Confidentialite et securite restantes.** L'email du representant d'un bureau d'etudes n'est plus affiche publiquement ; la fiche renvoie vers la boite de l'association. La politique de confidentialite et les CGU sont publiees ; le recepisse APDP est en cours d'obtention. Restent le message d'inscription qui permet de deviner qu'un email existe, une vue du Bureau sur les demandes de mise en contact, le renvoi dedie des emails d'acces et la revue de deploiement. R16 est clos sur decision du responsable : production HTTPS, sans sous-domaines.
4. **Ameliorations P2/P3.** Miniatures, brouillons contenant des pieces sensibles, galeries, affichage et performance. Le Bureau et COMPTA peuvent corriger une date d'affiliation connue ; les dates importees restent non verifiees et ne sont pas affichees comme anciennete publique. Ajouter des tests cibles aux corrections et traiter progressivement la dette R12/R15.
5. **Controle final des donnees importees.** Apres les modifications, comparer la base de dev a `input/dev_baseline_20261204.dump` et les 104 fichiers au manifeste `input/dev_media_baseline_20261204.sha256` pour verifier qu'aucune donnee metier importee n'a ete alteree. Ces deux references locales sont ignorees par Git. Les tests qui ecrivent doivent utiliser une base de test distincte. Les donnees de production importees sont du contexte local, pas une etape de correction de l'audit.

**Environnement local deja prepare :** le schema Django est migre dans PostgreSQL `amee`. `scripts/import_legacy_mariadb.py` a importe les donnees compatibles du dump : 27 comptes, 24 adhesions, 19 profils roster, 70 transactions et les autres tables peuplees. L'archive media contenait 104 fichiers ; 24 fichiers prives ont ete deplaces dans `private_media/` sans recompression. Les sessions, les migrations, les permissions et les journaux admin du dump ont ete exclus. Le `.env` local a `DEBUG=True`. Les champs ajoutes depuis le dump gardent leurs valeurs par defaut.

Le dump et les medias contiennent des donnees personnelles reelles. Ils restent locaux et ignores par Git ; un jeu anonymise sera preferable pour un environnement partage.

> **Décision du 2026-12-04 — Roster de la vitrine retiré.** La liste publique apportait peu au visiteur : fiches anonymes, détail réservé aux comptes et mise en contact possible seulement dans l'espace pourvoyeur. Le menu et le pied de page ne pointent plus vers cette page. Les anciennes adresses `/web/roster/` et `/web/roster/<id>/` redirigent vers l'accueil pour les visiteurs, vers la liste ou la fiche de l'espace pourvoyeur pour un compte `CLIENT` actif. Le choix de montrer nom et photo reste facultatif, mais concerne désormais les pourvoyeurs connectés ; les photos de consultants ne sont plus servies anonymement. Les sections historiques ci-dessous conservent les anciennes décisions.

> Estimation du reste identifié : [estimation-rattrapage-et-audit-ui.md](estimation-rattrapage-et-audit-ui.md). Audit de l'interface publique : [audit-ui-site-public.md](audit-ui-site-public.md). Les sections ci-dessous conservent l'historique des décisions ; leur état actuel est à recouper avec les suivis de `registre-risques.md`.

> **Etat au 2026-11-02 (fin du lot « reste de la phase 4 »)**: sont faits et decrits dans `registre-risques.md` (sections « Suivi ») : newsletter (point 1), inscriptions et comptes (point 2, sauf message « un compte existe deja » ; la limitation des demandes de reinitialisation a ete faite ensuite), formulaire de contact (point 3), types d'articles et offres sans date limite (point 5), coordonnees, frais et annee de creation (point 6), roster public (point 7, ensuite retire de la vitrine), fichiers (point 8, hors miniatures et antivirus). Les autres paragraphes ci-dessous sont historiques ; utiliser la liste de reprise en tete de document.

Date: 2026-11-02
Liste des points a traiter quand on passera au backend. Ils ont ete reperes pendant la refonte du frontend (site public, inscription, connexion). Les risques plus generaux restent dans `registre-risques.md`.

Priorite: P1 = a traiter avant la mise en production, P2 = important, P3 = confort.

## 1. Newsletter (P2)

**Statut actuel : fait.** Double confirmation, desabonnement, anti-abus, envoi par edition et suivi du Bureau sont decrits dans `registre-risques.md`. Seule la mise en forme HTML des emails reste facultative.

**Etat**: le bloc est affiche sur la page Publications (`web_public/templates/web_public/publications/publications.html`) et en fin d'article (`article_detail.html`), via `components/newsletter.html`. Il n'envoie rien: ce n'est pas un `<form>`, le bouton affiche seulement « L'inscription sera bientot disponible » et l'adresse n'est pas enregistree. Un test verifie qu'aucune donnee ne part (`test_newsletter_n_envoie_rien`).

**A faire**
- Modele d'abonne: email unique (insensible a la casse), date, langue, statut (en attente / confirme / desabonne), jeton de desinscription.
- Vue d'inscription (POST, CSRF) et remplacement du bouton `type="button"` par un vrai formulaire.
- Double confirmation par email (lien de confirmation), pour eviter les inscriptions a l'insu des personnes.
- Lien de desinscription dans chaque envoi, et page de desinscription.
- Envoi: decider du mecanisme (commande planifiee, service d'emailing externe) et du declencheur (nouvelle publication, resume periodique).
- Protection contre les abus: limitation de debit, champ piege (honeypot).
- Conformite: mention d'information sur le traitement de l'adresse, conservation, export et suppression des donnees.
- Backoffice: liste des abonnes, export, desabonnement manuel.
- Retirer le script provisoire dans `base_site.html` (« Newsletter: affichage seulement »).

## 2. Inscription et comptes

**Statut actuel : principalement fait.** Confirmation par email, choix du mot de passe, limitation de connexion et de reinitialisation sont implementees. Restent le message « un compte existe deja » et un renvoi dedie des emails d'acces. Les constats ci-dessous decrivent l'etat initial.

- **Expert sans email ni mot de passe (P1)**: `register_view` cree le compte membre sans mot de passe et n'envoie aucun email, alors que la page promet « Consultez votre email pour la suite ». Envoyer un email de confirmation et un lien pour definir le mot de passe, ou le faire a la validation par le Bureau.
- **Emails d'acces en echec silencieux (P1)**: `fail_silently=True` dans `register_view` (employeurs) et `backoffice/web_views.py`. Journaliser les erreurs et permettre un renvoi.
- **Mot de passe envoye en clair par email (P2)**: pour les employeurs, un mot de passe temporaire est envoye par email. Preferer un lien de definition du mot de passe.
- **Connexion (P2)**: `?next=` est desormais suivi (redirection interne seulement) et les echecs de connexion sont limites (fait en phase 4). Reste: limiter les demandes de reinitialisation du mot de passe.
- **Doublon d'email detecte trop tard (P2)**: l'utilisateur ne l'apprend qu'a l'envoi final, apres avoir televerse ses documents. Le frontend conserve maintenant sa saisie (section 9), mais l'erreur doit etre detectee a l'etape 1: ajouter un point d'acces `GET /inscription/verifier-email/?email=...` (reponse disponible / deja utilise, sans reveler plus, avec limitation de debit) appele a la sortie du champ.
- **Doublons d'email (P3)**: l'unicite est verifiee par le formulaire pour les employeurs et par la vue pour les experts. Harmoniser.

## 2 bis. Inscriptions: confirmation par email, fin du filtre par domaine (phase 4, FAIT le 2026-11-02)

**Realise**: voir « Suivi - phase 4, lot inscriptions » dans `registre-risques.md`. Le texte ci-dessous garde la decision et la liste des travaux; les points non faits sont listes dans le suivi.

**Etat**: `register_view` valide automatiquement un client dont l'email n'est pas gmail / yahoo / hotmail / outlook; les autres attendent le Bureau (liste en dur `providers_publics`, `portals/views.py`). L'inscription des candidats a l'adhesion (formulaire avec diplome et CV) n'a aucune verification d'email: le compte est cree et actif aussitot.

**Origine de la regle**: seuls les pourvoyeurs d'emploi devaient s'inscrire comme clients, et le nom de domaine propre servait a les distinguer des particuliers. Les regles ont change: le filtre est juge discriminant (une petite structure peut utiliser une adresse gmail) et il cree des allers-retours avec le Bureau.

**Decision (2026-11-02)**: une seule regle pour les deux formulaires d'inscription: celui du **candidat a l'adhesion** (qui souhaite devenir membre) et celui du **pourvoyeur d'emploi**.

1. **Controle anti-abus d'abord.** Avant tout email: limitation de debit, champ piege (honeypot), delai minimal de remplissage, anti-robot si necessaire. Une inscription detectee comme robot ou menace ne recoit **aucun** email de confirmation. La reponse affichee reste la meme que pour une inscription normale, pour ne rien reveler du controle.
2. **Email de confirmation pour demarrer.** Envoye seulement aux inscriptions qui passent le controle: lien a usage unique et a duree limitee. Tant que l'email n'est pas confirme, le compte n'est pas active.
3. **Pourvoyeur d'emploi: validation automatique.** Il ne paie rien a l'association. Quand il a passe le controle et confirme son email, il est valide et obtient l'acces a la plateforme, quel que soit son fournisseur d'email (gmail compris), comme aujourd'hui ceux qui ont un domaine propre. Plus de validation manuelle a l'entree, donc moins d'allers-retours et de suivi pour le Bureau.
4. **Candidat a l'adhesion: inscription en deux etapes (decision 2026-11-02).**
   - **Etape 1, formulaire public, sans aucun document.** Prise de contact seulement: nom, prenom, email, telephone (avec indicatif pays). Valide: case a cocher d'acceptation du traitement des donnees (horodatee, voir risque R17) et pays de residence en option. Rien d'autre: l'eligibilite et les pieces viennent apres.
   - **Confirmation par email**, envoyee seulement aux inscriptions qui passent le controle anti-abus (point 1). Le lien confirme l'adresse et sert aussi a **choisir son mot de passe** (meme mecanisme que les liens de `amee/mailing.py`): une seule action pour le candidat, aucun mot de passe envoye.
   - **Etape 2, espace bride.** Une fois confirme et connecte, le candidat arrive dans un espace limite a son dossier: il renseigne l'eligibilite (option 1 ou 2, diplome, intitule, annee, experience) et televerse CV et diplome (fichiers privés, voir `amee/uploads.py`). Il n'a acces a rien d'autre (ni ressources, ni roster, ni opportunites) tant que son adhesion n'est pas validee.
   - **Ensuite la machine existante continue**: soumission du dossier, examen, paiement de l'adhesion et de la cotisation enregistre par la tresorerie, validation roster.
   - **Consequence sur les donnees**: aucun CV ni diplome n'est stocke avant la confirmation de l'email, ce qui regle la question de la conservation de donnees personnelles de comptes jamais confirmes. Il reste a purger les comptes jamais confirmes apres un delai (par exemple 7 jours, commande planifiee) et ceux dont le dossier reste incomplet trop longtemps (a fixer).
5. **Garde-fou apres coup.** Le Bureau peut suspendre ou refuser un pourvoyeur a posteriori (abus signale); la suspension coupe l'acces.

**A implementer**
- Candidat a l'adhesion: formulaire public reduit (contact), page de confirmation + choix du mot de passe, espace bride avec le formulaire d'eligibilite et les pieces (vue protegee: role `VISITEUR`, redirection depuis `redirect_user_by_role`, qui ne sait pas l'orienter aujourd'hui), purge des comptes non confirmes.
- Statuts du dossier: `EMAIL_A_CONFIRMER` -> `DOSSIER_A_COMPLETER` -> `EN_ATTENTE` (soumis) -> `VALIDE` / `REFUSE` (aujourd'hui `Membership.statut` n'a que les trois derniers).
- Statut intermediaire « email a confirmer » avant « valide » (a la place de `AUTO` / `EN_ATTENTE` deduits du domaine), et page de confirmation.
- Module de controle anti-abus reutilisable par toutes les inscriptions (et par le formulaire de contact, point 3, et le point `verifier-email` de la section 2).
- Renvoi du lien de confirmation, avec limitation de debit.
- Retirer `providers_publics`, adapter les tests, les textes du site et la FAQ qui evoquent la regle.
- Action « suspendre » pour le Bureau sur un pourvoyeur.

**Vocabulaire (fait le 2026-11-02)**: le code garde « client » (role `CLIENT`, `ClientProfile`, URLs, templates). Seule l'interface change, avec un terme unique: **pourvoyeur d'emploi** (pluriel: pourvoyeurs d'emploi). Remplace « client », « employeur », « recruteur », « institution / recruteur » et « entreprises partenaires » dans les ecrans, emails, messages, libelles du backoffice et l'admin. Le libelle du role `CLIENT` est « Pourvoyeur d'emploi ». A garder pour les nouveaux textes. Le mot « candidat a l'adhesion » designe celui qui souhaite devenir membre (et non « expert », reserve aux membres du roster).

**Suivi du 2026-12-06** : les commandes historiques de démonstration `seed_clients` et `seed_missions` ont été supprimées. Les comptes de test locaux sont centralisés dans `backoffice/management/commands/seed_comptes_test.py` et utilisent le domaine réservé `example.test`.

## 3. Formulaire de contact (P2)

**Statut actuel : fait.** Formulaire Django, anti-abus, expediteur et destinataire configures, erreurs d'envoi signalees (suivi phase 4).

- `contact_view` utilise l'adresse saisie par le visiteur comme expediteur. Beaucoup de serveurs de messagerie rejettent ce cas (SPF/DKIM). Envoyer depuis l'adresse de l'association avec `reply_to` vers le visiteur.
- Adresse destinataire en dur (`contact@amee-ml.com`): la lire depuis la configuration.
- Aucune validation cote serveur, aucune protection anti-robot, `except Exception` qui masque la cause.
- Utiliser un vrai `Form` Django (le formulaire HTML est maintenant en place).

## 4. Visibilite des donnees personnelles

- **Profil roster public (P1)**: fait en phase 3 (consentement supprime, statut et adhesion verifies, detail reserve aux comptes connectes).
- **Dates d'affiliation des bureaux d'etudes (P2)**: les 12 bureaux ont la meme `date_affiliation` (2026-04-12), qui est la date de l'import et pas leur vraie date d'adhesion. La fiche publique n'affiche donc pas « Membre depuis ». Renseigner les vraies dates, puis reafficher le badge.
- **Email de contact des bureaux d'etudes (P3)**: `Organization.email_contact` est obligatoire mais n'est affiche nulle part. Decider si on le publie sur la fiche. Aucun bureau n'a de representant officiel renseigne: ce bloc n'apparait que s'il est rempli.
- **Email du representant d'un bureau d'etudes (P2)**: `organization_detail` affiche publiquement l'email du representant. Confirmer que c'est voulu.
- **Mot du president**: s'affiche tel quel sur le site. Prevoir une validation avant publication.

## 5. Publications et contenus

**Statut actuel : partiel.** Types d'articles et offres sans date limite corriges. Compteur de lectures, galeries et enrichissement editorial restent a evaluer selon les besoins.

- **Types d'articles non declares (P2)**: la base contient `WEBINAIRE` et `CAMPAGNE`, absents de `Article.TYPE_CHOICES`. Ils s'affichent via un libelle de secours. Les ajouter aux choix (et aux traductions) ou les corriger dans les donnees.
- **Offres sans date limite (P2)**: `Opportunity.date_limite` peut etre vide, et ces offres ne s'affichent jamais (filtre `date_limite__gte`). Decider: afficher a la fin, ou rendre la date obligatoire.
- **Compteur de lectures (P3)**: `lectures += 1` a chaque affichage, robots compris et sans protection contre les acces simultanes. Utiliser une expression `F()` et ignorer les robots.
- **Texte brut (P3)**: le contenu des articles est un texte simple decoupe en paragraphes. Si des intertitres, listes ou liens sont voulus, ajouter un editeur de texte riche (en nettoyant le HTML a l'enregistrement).
- **Titres de photos (P3)**: les titres sont des noms de fichier (`1791541811543.jpg`). Le site ne les affiche plus; nettoyer ou supprimer le champ.
- **Galeries (P3)**: `gallery_list` affiche toutes les galeries (pas d'etat « publie ») et compte les photos une requete par galerie. Ajouter un etat de publication et un `annotate(Count)`.

## 6. Configuration et donnees d'organisation

**Statut actuel : fait pour les coordonnees, frais et annee de creation.** Ces informations sont lues depuis `ParametresAssociation` (suivi phase 4). Les lignes suivantes gardent le constat initial.

- **Coordonnees (P2)**: adresse, telephone, email et LinkedIn sont dans `web_public/context_processors.py`. Les deplacer vers la configuration ou un modele modifiable depuis le backoffice. **Adresse confirmee (2026-11-02)**: Hamdallaye ACI 2000 (appliquee dans `SITE_INFO`; la maquette disait Yirimadio, a ne pas reprendre).
- **Frais d'adhesion (P2)**: 5 000 et 10 000 FCFA sont en dur dans `adhesion_info_view`, sans lien avec la tresorerie. Les lire depuis la configuration ou un modele, pour qu'un changement de tarif ne demande pas de modifier le code.
- **Annee de creation (P3)**: `2016` est ecrit dans les gabarits, alors que la date complete est dans la vue `about_association`.

## 7. Page Roster publique (fait en phase 3)

**Statut actuel : retiree de la vitrine le 2026-12-04.** Recherche et mise en contact restent dans l'espace pourvoyeur. L'enrichissement des anciennes cartes publiques n'est plus une tache ; le reglement reste a traiter.

Voir le suivi de la phase 3 dans `registre-risques.md`. Restent: le texte du reglement, l'enrichissement des cartes (photos exclues par decision) et la liste du Bureau.

## 7 bis. Reglement du roster: texte a rediger (P1)

**Etat**: l'enrolement au roster exige une case « J'ai lu et j'accepte le reglement du roster AMEE », horodatee (`ConsultantProfile.reglement_accepte_le`). Mais **le texte du reglement n'existe pas encore**: la case ne renvoie vers aucun document, donc l'acceptation ne porte sur rien de precis.

**A faire**
- Rediger le texte du reglement avec le Bureau (a faire avant la mise en production). Contenu a couvrir au minimum: conditions d'eligibilite, obligations du consultant, gestion des incidents et des sanctions (niveaux, suspension, bannissement), mise a jour du profil, protection des donnees personnelles et visibilite du profil, role de la plateforme dans la mise en contact, procedure de reexamen.
- Decider du format et de l'emplacement: page dediee du site (par exemple `/web/roster/reglement/`) ou document PDF publie en ressource, et lier la case a cocher vers ce texte (ouverture dans un nouvel onglet).
- Versionner le reglement: conserver le numero de version (ou la date) accepte avec l'horodatage, pour savoir a quelle version chaque consultant a donne son accord. Prevoir une nouvelle acceptation quand le texte change de maniere significative.
- Rattacher le texte a la FAQ et a la page « Devenir membre » (`adhesion_info`), qui evoquent deja les regles de sanction.
- Les consultants valides avant la redaction du reglement n'ont pas de date d'acceptation: leur demander de l'accepter a leur prochaine connexion, ou a la mise en production.

## 7 ter. Visibilite du consultant et mise en contact (phase 3 bis, decision du 2026-11-02, FAIT)

**Etat d'avancement**: construit le 2026-11-02 avec les trois propositions validees (demande directe, mission en option; acceptation = nom, prenom, photo, email, telephone, LinkedIn et CV public, jamais CV d'evaluation, diplomes ni attestations; acces permanent, retirable par le consultant). Details et reste a faire en fin de section.

**Principe**: le cloisonnement entre pourvoyeur d'emploi et consultant est retire **petit a petit**. On n'attend plus une collaboration pour debloquer les informations: une **demande de mise en contact** acceptee par le consultant suffit.

**1. Publication facultative sur le site public (opt-in)**
- On demande au consultant s'il souhaite que certaines informations soient publiees sur le site public. Reponse **facultative**, non cochee par defaut, modifiable librement a tout moment (sans revalidation). Ce n'est pas le consentement obligatoire supprime en phase 3: ici le refus n'empeche rien.
- Si oui: **nom, prenom et photo** sont affiches dans le Roster public, avec les elements de presentation utiles (titre, domaines, etc.) pour interesser les pourvoyeurs d'emploi et donner envie a d'autres de s'enroler. Le consultant est informe, avant de cocher, de ce qui sera visible.
- Si non: le profil reste anonyme comme aujourd'hui (ni nom, ni photo).
- Dans les deux cas, il faut **se connecter** pour voir le reste du profil.

**2. Informations de prise de contact = une demande de connexion**
- Les informations de contact ne sont plus gerees champ par champ: elles sont simplifiees en une **demande de connexion**. Le pourvoyeur demande la mise en contact; **si le consultant l'accepte, le pourvoyeur a acces** aux informations de contact et au CV du consultant. Sinon rien ne change.
- Le consultant voit, dans la fenetre d'acceptation, un texte qui explique ce que l'acceptation signifie (liste exacte de ce que le pourvoyeur pourra voir ou telecharger, et pour quelle duree).
- L'acces ne depend plus de `deja_collabore` (collaboration confirmee): il depend de la demande acceptee.

**3. Consequences techniques (a faire)**
- Champ d'opt-in sur `ConsultantProfile` (par exemple `publication_publique` + date), case dans le formulaire de disponibilite et a l'enrolement, texte d'information.
- Roster public: afficher nom, prenom et photo seulement si l'opt-in est actif (regle de livraison de la photo dans `amee/private_files.py`, comme pour le Bureau).
- Nouveau modele de demande de mise en contact pourvoyeur -> consultant (statuts en attente / acceptee / refusee, message, date, retrait possible par le consultant), notifications, ecrans cote consultant (avec fenetre d'acceptation) et cote pourvoyeur. Aujourd'hui `ContactRequest` est lie a une mission (unique par mission et consultant): a faire evoluer ou a completer.
- Remplacer, dans la fiche expert du pourvoyeur, les tests `deja_collabore` par « demande acceptee » pour le nom, la photo, l'email, le telephone, LinkedIn et le CV public.
- Corriger l'affichage de la nationalite et du pays de residence (lus par erreur sur le profil roster, donc toujours vides).
- Mettre a jour les tests de `roster/tests.py` qui verifient l'anonymat (`test_roster_public_ne_montre_ni_identite_ni_contact`, `test_detail_roster_pour_un_pourvoyeur_sans_contact`).

**Realise**
- `ConsultantProfile.publication_publique` (+ date), case facultative a l'enrolement et dans la disponibilite, texte d'information; nom, prenom et photo affiches dans le Roster public seulement si le consultant l'a choisi; photo livree publiquement dans ce cas seulement.
- `interactions.DemandeContact` (en attente / acceptee / refusee / acces retire), `interactions/services.py`, ecrans consultant (liste et fenetre d'acceptation qui detaille ce qui est partage) et pourvoyeur (demande depuis la fiche expert), notifications et emails.
- Garde-fous: une seule demande vivante par couple, delai de 30 jours apres un refus ou un retrait, plafond de 20 demandes en attente par pourvoyeur.
- Une mission confirmee accorde d'office l'acces (migration de rattrapage pour les collaborations existantes).
- Le CV public n'est plus livre a tout pourvoyeur mais seulement apres acceptation; la liste des experts du pourvoyeur ne montrait pas le nom par erreur de gabarit (`get_full_name` sans condition) et le titre de la fiche le divulguait: corriges. Nationalite et residence lues sur le compte utilisateur et montrees apres acceptation seulement.

**Reste a faire**
- Vue du Bureau sur les demandes de mise en contact (suivi, abus).
- Nationalite et pays de residence: decider s'ils sont montres avant acceptation.
- Relecture par le Bureau du resume public avant publication (peut contenir un nom ou un contact).
- Piece `postuler.html` (ancien formulaire roster) non utilisee: a supprimer.

**Points qui avaient ete a confirmer (valides)**
- La demande de connexion doit-elle etre liee a une mission, ou directe entre un pourvoyeur et un consultant (proposition: directe, mission en option)?
- Liste exacte de ce que l'acceptation debloque (proposition: nom, prenom, photo, email, telephone, LinkedIn, CV public; jamais le CV d'evaluation, les diplomes ni les attestations).
- Duree et retrait de l'acces (proposition: permanent, retirable par le consultant a tout moment).

## 8. Fichiers televerses

**Statut actuel : verification du type, tailles, noms opaques et stockage prive faits.** Restent miniatures, decision antivirus et gestion des brouillons sensibles. Le paragraphe « Etat actuel » et les points 1 a 3 ci-dessous sont des constats initiaux, deja corriges selon le suivi de phase 1.

**Etat actuel**: la validation se limite a l'extension et a la taille, et existe en trois exemplaires qui ne disent pas la meme chose: `portals/forms.py` (pdf, doc, docx), `roster/forms.py` (pdf, doc, docx, jpg, jpeg, png) et `missions/forms.py` (`validate_file`). Un fichier renomme `.pdf` passe.

1. **Verification du vrai type (P1)**: ne plus se fier a l'extension ni au `Content-Type` envoye par le navigateur. Controler la signature du contenu (PDF: `%PDF-`; Word `.docx`: archive ZIP contenant `word/`; `.doc`: signature OLE; JPEG/PNG: signature, puis ouverture avec Pillow pour les images). Refuser sinon, avec un message clair.
2. **Standardiser (P1)**: un seul module (par exemple `amee/uploads.py`) avec des profils nommes (`DOCUMENT` = pdf/doc/docx, `IMAGE` = jpg/png/webp, `PIECE_JUSTIFICATIVE` = documents + images), la taille maximale en un seul endroit, et un validateur Django reutilisable. Remplacer les trois copies. Les formulaires doivent declarer le profil, et le gabarit en deduit `data-accept` et `data-max-mb` (c'est deja le cas pour l'inscription).
3. **Noms et stockage (P2)**: ne pas conserver le nom d'origine tel quel (caracteres, doublons, noms trop longs); generer un nom unique en gardant l'extension verifiee. Les CV et diplomes sont des donnees personnelles: ne pas les exposer par une adresse publique devinable (aujourd'hui sous `media/adhesion/...`), et prevoir une livraison controlee pour le Bureau.
4. **Analyse antivirus (P3)**: a evaluer selon l'hebergeur (ClamAV).
5. **Miniatures avec Pillow (P2)**: Pillow est deja dans `requirements.txt`, mais n'est utilise nulle part pour generer des miniatures. Generer a l'enregistrement, pour les photos de galerie, les images d'articles et les avatars: une miniature carree (par exemple 96 px pour les avatars et la bande du carrousel), une taille moyenne pour les cartes (par exemple 640 px de large) et la version originale reduite (par exemple 1600 px maximum), au format WebP avec repli JPEG, en corrigeant l'orientation EXIF et en retirant les metadonnees (position GPS). Stocker les miniatures a cote de l'original et les servir via un attribut du modele (`photo.thumb.url`). Aujourd'hui les cartes et le carrousel chargent l'image originale en pleine taille: gain direct de poids de page. Prevoir une commande pour regenerer les miniatures des images existantes (les ~100 fichiers importes de la production).
6. **Photos des galeries (P3)**: les titres sont des noms de fichier; les remplacer par un nom lisible ou supprimer le champ.

## 9. Brouillon de formulaire (fait cote frontend, a connaitre)

**Fait**: `web_public/static/web_public/js/amee-forms.js`. Un formulaire marque `data-draft="nom"` garde sa saisie sur l'appareil: le texte dans `localStorage`, les fichiers dans `IndexedDB`. Elle est restauree apres une erreur de validation ou un rechargement, avec un avertissement et un bouton « Effacer le brouillon ». Le brouillon expire au bout de 24 h et il est efface a la reussite (le message Django porte `extra_tags="<nom>"`, rendu en `data-clear-draft`). Les champs mot de passe et caches ne sont jamais conserves. Le meme module controle l'extension et la taille des fichiers des le choix (`data-accept`, `data-max-mb`). Applique pour l'instant a l'inscription expert et employeur.

**A faire**
- **Standardiser (P2)**: appliquer `data-draft` aux autres formulaires longs ou avec fichiers (candidature roster, creation de mission, documents de mission, edition de profil) quand ils seront migres vers le design system.
- **Donnees personnelles (P2)**: le brouillon d'un CV ou d'un diplome reste dans le navigateur jusqu'a 24 h. Sur un ordinateur partage, c'est une exposition. Le bouton d'effacement est la mitigation actuelle; envisager de ne pas conserver les fichiers pour les formulaires sensibles, ou de les purger a la deconnexion.
- **Le controle cote client ne protege pas (rappel)**: il ne remplace pas les verifications du point 8, qui font foi.
- **Test automatique (P3)**: le comportement a ete verifie avec un navigateur simule (jsdom), mais ce test n'est pas dans le depot. Ajouter une petite suite JS ou un test de bout en bout (Playwright) si le projet en veut une.
