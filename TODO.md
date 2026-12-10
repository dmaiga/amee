# TODO

Les lots 1 à 12 (corrections rapides, formulaires, wizard roster, réseau de contacts, messagerie, tickets, signalement depuis une mission, pages légales, conservation des données, vocabulaire, file d'e-mails) sont livrés et commités ; leur détail est dans l'historique git (`git log`).

Les lots **13 à 24** viennent de la revue UX du 2026-12-08. Chacun s'appuie sur un document de [docs/conception/](docs/conception/README.md) : le lire avant de commencer le lot, c'est lui qui porte les décisions. Ce qui reste d'exploitation (récépissé APDP, tâches planifiées LWS, contrôle de déploiement) est dans [docs/audit/suivi-ecarts-restants.md](docs/audit/suivi-ecarts-restants.md), avec les validations attendues de ta part pour ces lots.

## Règles pour les lots

- **Fin de lot** : suite de tests complète verte, cases cochées, décisions notées sous le lot, puis un commit par lot (sans attribution Claude). Ne pas enchaîner sur le lot suivant avant ce commit.
- **Reprise** : un lot commencé non terminé se reprend à sa première case non cochée ; noter sous le lot ce qui est déjà fait et pourquoi on s'est arrêté.
- **Nommage** : dans le code, le rôle s'appelle `pourvoyeur` (jamais `client`, réservé au client de test Django). Les demandes utilisent `demandeur` / `destinataire`. Vocabulaire de l'interface : [docs/vocabulaire.md](docs/vocabulaire.md).
- **E-mails** : tout envoi passe par `amee/courrier.py::envoyer` (canal immédiat ou différé, voir [docs/deploy/cron.md](docs/deploy/cron.md)) ; un test de garde l'impose.
- **Vocabulaire** : le test `amee/test_vocabulaire.py` doit rester vert ; adapter ses listes quand un libellé change volontairement.
- **Pages** : `amee/test_pages_sans_erreur.py` balaie les pages ; toute nouvelle page y est couverte.

## Ordre et dépendances

```
13 Socle d'espaces ─┬─ 14 Menu membre-consultant ─┬─ 22 Profil privé
                    ├─ 18 Navigation pourvoyeur ──┤
                    └─ 21 Groupe de gestion       └─ 19 Messagerie
15 Composants et rendu des formulaires ─┬─ 16 Formulaires prioritaires
                                        ├─ 17 Pages (cartes, listes)
                                        └─ 20 Contenus du backoffice
23 Cadrage des modèles (étude) ── avant 22 pour la partie identité
24 Reversement documentaire ── en dernier
```

13 et 15 peuvent démarrer en parallèle. Ordre conseillé : **13, 15, 14, 16, 18, 17, 20, 19, 21, 23, 22, 24**.

## Lot 13 — Socle d'espaces (correctif d'architecture)

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md), [navigation-membre-consultant.md](docs/conception/navigation-membre-consultant.md).

- [x] Une seule fonction commune choisit le gabarit **selon l'espace demandé**, jamais selon le rôle ; elle remplace les trois `_base_template` de `tickets`, `messagerie` et `quality_control`.
- [x] Fonction `acces_gestion(user)` qui dit si la personne peut entrer dans le backoffice (implémentation actuelle : rôles BUREAU, COMPTA, SUPERADMIN ; le lot 21 la remplace sans toucher aux appelants).
- [x] Bascule d'espace : liste déroulante en haut de la barre latérale (espace actif avec bordure, autre espace proposé), visible seulement avec un accès à la gestion.
- [x] Retirer le lien « Espace Bureau » du menu membre-consultant.
- [x] Logo AMEE dans l'en-tête du menu membre-consultant, retirer « (Espace membre-consultant) ».
- [x] « Assistance » visible par tous les membres et les candidats.
- [x] Tests : un consultant du Bureau voit le gabarit consultant sur assistance, messagerie et signalement ; un consultant ordinaire n'a aucune entrée de gestion et reçoit un refus sur le backoffice.

**Fait et décisions (lot 13)** :
- `amee/espaces.py` : `acces_gestion`, `espace_personnel`, `gabarit_espace(user, gestion)`, `espaces_disponibles`, et le context processor `contexte_espaces` (variables `espaces` et `espace_actif`). L'espace actif se déduit de l'URL : `/backoffice/` est la gestion, le reste l'espace personnel.
- **Le défaut était dans les tickets seuls** : la messagerie et les signalements ne choisissaient déjà pas le gabarit selon le Bureau. Ils utilisent maintenant la fonction commune, sans changement de comportement.
- **Tickets : deux espaces, deux jeux d'URL.** `/tickets/` est l'assistance personnelle (ses propres tickets, toujours le formulaire utilisateur) ; `/backoffice/tickets/` (`bo_tickets_liste`, `bo_ticket_nouveau`, `bo_ticket_detail`) est le traitement par la gestion. Un ancien lien `/tickets/…` d'une personne de la gestion redirige vers la gestion. Les notifications aux personnes du Bureau pointent vers la gestion.
- **Conséquence voulue** : un consultant du Bureau peut ouvrir un ticket pour lui-même (avant, son accès de gestion le lui interdisait) ; sa réponse depuis son espace compte comme celle d'un utilisateur, et il n'est pas prévenu de son propre ticket.
- Les fonctions de `tickets/services.py` reçoivent un paramètre `gestion` ; sans précision il est déduit de l'accès (compatibilité des appels existants).
- Bascule : `portals/templates/_bascule_espace.html`, insérée dans les trois barres latérales, visible seulement avec deux espaces.
- Le titre « Mon espace membre-consultant » de la page d'accueil reste : il sera retravaillé au lot 14.
- Reporté au lot 14 : l'assistance du **candidat à l'adhésion** (il n'a pas encore d'espace membre actif).
- Test de garde des e-mails : `tester_email.py` ajouté aux exceptions (il valide le SMTP réel, hors file).

**Suite du lot 13 (2026-12-09), pastilles de l'assistance** :
- [x] **Côté utilisateur** (membre, consultant, pourvoyeur, candidat) : pastille sur « Assistance » dans le menu quand le Bureau a répondu (ou ouvert un ticket pour lui) et qu'il n'a pas encore rouvert ce ticket ; « Nouvelle réponse » sur la ligne du ticket dans sa liste. Elle s'éteint à l'ouverture du ticket. Sa propre réponse, les tickets des autres et les tickets internes ne comptent jamais. Champ `Ticket.lu_par_utilisateur_le` (migration 0003) ; les tickets existants sont réputés lus (migration 0004), pour éviter une rafale de pastilles au déploiement.
- [x] **Côté gestion** : la pastille « Tickets d'assistance » comptait seulement les tickets « Ouverts ». Elle compte maintenant ceux qui attendent le Bureau : tickets ouverts, et tickets non résolus dont le dernier message vient de l'utilisateur (avant, une relance sur un ticket « En cours » ne l'allumait pas, seule la cloche l'indiquait).
- À savoir : la messagerie interne a sa propre pastille (messages non lus) ; l'assistance et la messagerie restent deux compteurs distincts.

## Lot 14 — Menu du membre et du consultant par situation

Conception : [navigation-membre-consultant.md](docs/conception/navigation-membre-consultant.md). Dépend de 13.

- [x] Fonction qui donne la situation de la personne : candidat à l'adhésion, membre actif, candidat au roster, consultant validé.
- [x] Menu en blocs : Communauté, Mon activité, Mon réseau, Aide ; contenu selon la situation (tableau du document).
- [x] « Appels à mission » dans Mon activité ; lecture seule pour le membre actif, avec « Devenir consultant » à la place de la candidature.
- [x] Le candidat à l'adhésion voit les articles publics.
- [x] « Mes signalements » sous Aide, pour le consultant validé.
- [x] Accueil orienté actions par situation, avec pastilles.
- [x] Tests par situation (une entrée absente n'est pas seulement masquée : l'accès est refusé côté serveur).

**Fait et décisions (lot 14)** :
- `amee.espaces.situation(user)` : `CANDIDAT` (rôle VISITEUR), `MEMBRE_ACTIF`, `CANDIDAT_ROSTER` (profil brouillon, soumis ou refusé), `CONSULTANT` (profil validé). Exposée aux gabarits par `contexte_espaces` ; le menu (`base_espace.html`) en dépend. Un consultant **indisponible** reste `CONSULTANT` : il retrouve ses invitations et ses missions.
- **Menu** : Accueil et Mon profil ; Communauté (Articles, Opportunités, Ressources) ; Mon activité (Appels à mission, Invitations, Mes missions) ; Mon réseau (Réseau, Mises en relation, Messagerie) ; Aide (Assistance, Mes signalements). Le membre non consultant voit « Appels à mission » en fin de Communauté (lecture seule). Les entrées n'ont pas de version grisée.
- **Deux écarts côté serveur corrigés** : (1) `portal_access_required("consultant")` ne vérifiait que l'adhésion ; il exige maintenant un profil consultant validé, ce qui ferme Invitations, Mes missions, Réseau, Mises en relation (y compris la réponse et le blocage) aux autres membres ; (2) le formulaire de candidature n'était masqué que dans l'affichage, le POST accepte désormais seulement un consultant validé.
- **Candidat à l'adhésion** : il avait un seul écran (la page du dossier, sur le gabarit du site public) et se voyait refuser les tickets. Il accède maintenant à l'assistance (`ROLES_ASSISTANCE`, qui ajoute VISITEUR à `ROLES_UTILISATEURS` sans l'étendre à l'ouverture d'un ticket par la gestion) ; son menu est Accueil (le dossier), Articles (articles publics du site) et Assistance. La page du dossier garde le gabarit public et gagne deux liens (assistance, articles) : la refondre dans le gabarit des espaces relève de la charte (lot 16/17).
- **« Mon profil » du candidat** : non repris. Il n'a pas de profil avant l'adhésion ; son dossier en tient lieu.
- **Accueil** : titre « Accueil » (plus « Mon espace membre-consultant »). Le bloc « Réponses à donner » n'apparaît que pour un consultant validé ; la carte « Mon parcours consultant » existait déjà et porte le « Découvrir la candidature » du membre. Le bouton de la fiche d'appel devient « Devenir consultant ».
- **Messagerie et signalements** : toujours gardés par le **rôle** (CONSULTANT ou POURVOYEUR) côté serveur et par `messagerie_non_lus` côté menu. Un consultant dont le rôle est BUREAU (compte de test `bureau`) ne les voit donc pas : c'est le même défaut « rôle contre identité » qu'au lot 13, à traiter avec le lot 22 (identité) plutôt qu'ici.
- **À surveiller** : un candidat peut ouvrir des tickets sans limite. Si des abus apparaissent, plafonner le nombre de tickets ouverts par personne.

**Suite du lot 14 (2026-12-09), le candidat dans l'espace** :
- [x] Le dossier d'adhésion s'affiche dans le gabarit de l'espace (menu, haut de page), plus sur celui du site public ; formulaire rendu par le gabarit commun des champs, libellés lisibles.
- [x] Nouveau niveau d'accès « espace » (`portal_access_required("espace")`, `PortalAccessMixin`) : articles, ressources (non réservées aux membres), profil, modification du profil, adhésion et assistance sont ouverts au candidat sans attendre la validation.
- [x] Menu du candidat : Accueil (son dossier), Mon profil, Articles, Ressources, Assistance.
- [x] Fonctions de consultant et de mission fermées au candidat (parcours consultant, appels à mission, invitations, réseau, messagerie, opportunités) : il est ramené à son dossier **sans message d'erreur** (avant, il voyait « Votre adhésion n'est pas validée… » après avoir cliqué sur un lien du menu).
- [x] Un pourvoyeur qui ouvre une page de l'espace membre est renvoyé vers son tableau de bord.
- Décision : les opportunités restent réservées aux membres ; le candidat n'en a pas besoin avant la validation.
- À savoir : un membre dont l'adhésion a expiré garde l'accès « espace » (lecture, profil), comme le candidat.

## Lot 15 — Composants de page et rendu commun des formulaires

Conception : [charte-pages-formulaires.md](docs/conception/charte-pages-formulaires.md). Aucun écran ne change dans ce lot.

- [x] Jetons et échelle d'élévation (4 niveaux) et d'espacement dans `theme/static_src/css/app.css` ; recompiler `theme/static/`.
- [x] Composants : `amee-page`, `amee-page-header`, `amee-section`, `amee-item-card`, `amee-actions`, `amee-etat-vide`, badges d'état.
- [x] Variante compacte des tableaux (`table-compact`) pour le backoffice.
- [x] `FORM_RENDERER` avec gabarits du projet : champ (libellé au-dessus, obligatoire, aide, erreur) et widgets texte, liste, zone de texte, case, interrupteur, fichier.
- [x] Gabarits partagés : carte de section de formulaire, barre d'actions.
- [x] Test de garde : un champ sans libellé fait échouer la suite.
- [x] Revue visuelle sur un écran pilote : **close** (décision du 2026-12-10, voir ci-dessous).

**Fait et décisions (lot 15)** — lot **clos le 2026-12-10** :
- **Revue visuelle close sans travail supplémentaire** : l'adaptation au téléphone ne concerne que le **site public** et les espaces **pourvoyeur** et **membre-consultant**, pas l'administration (backoffice), qui n'a pas à faire l'objet d'une réflexion ni d'un travail sur ce point.
- **Pour mémoire** (page d'essai, plus requise) : lancer le serveur en `DEBUG=True`, se connecter, ouvrir `/_interface/composants/` (espace personnel) puis `/_interface/composants/?espace=gestion` (backoffice, tableaux compacts). Vérifier téléphone et ordinateur ; consigner tes retours sous ce lot avant de lancer les lots 16 et 17.
- **Noms** : les composants ont le préfixe `amee-` (convention déjà en place : `amee-panel`, `amee-page-title`), et non `.page` ou `.section-card` comme dans le document de conception.
- **Rendu des formulaires par le moteur de Django 5.2** (`FORM_RENDERER = TemplatesSetting`, `django.forms` ajouté après `theme` dans `INSTALLED_APPS`). **Aucun écran existant ne change** : les 27 gabarits qui écrivent `{{ form.champ }}` à la main ne passent pas par le nouveau gabarit de champ. Seuls `{{ form }}` et `as_div` l'utilisent.
- **Pas de gabarits de widget surchargés** : le style des champs vient du CSS (`.amee-champ` avec `:where()`, spécificité nulle), ce qui évite de redéfinir cinq gabarits de widgets et laisse gagner les classes déjà posées dans `forms.py` jusqu'au lot 16.
- **Erreurs** : le bloc d'erreurs porte l'identifiant `<champ>_error` que Django référence dans `aria-describedby`.
- **Cause trouvée du rendu « sans classes »** : `tailwind.config.cjs` ne scannait que `portals/` et `backoffice/` ; les pages d'assistance, de messagerie et de signalement (autres applications) n'avaient leurs classes compilées que par hasard. Les gabarits de `tickets`, `messagerie`, `quality_control` et `theme` sont maintenant analysés (CSS recompilé).
- **Garde-fous** : un test échoue si un champ visible d'un formulaire du projet a un libellé vide, si le CSS compilé ne contient pas les composants (rappel de recompiler), ou si une application des espaces disparaît de la configuration Tailwind. Le libellé manquant d'un champ déclaré sans `label` est impossible (Django en génère un).
- Échelle d'élévation protégée par `safelist` (un gabarit peut la citer dynamiquement).

## Lot 16 — Formulaires prioritaires

Conception : [charte-pages-formulaires.md](docs/conception/charte-pages-formulaires.md), et [candidature-consultant.md](docs/conception/candidature-consultant.md) pour la candidature au roster. Dépend de 15.

### 16a — Candidature consultant (refonte complète)

- [x] Corriger l'erreur de la page « Certifications et expériences » (`ValueError` sur le formulaire d'ajout d'une expérience, qui empêchait aussi d'ajouter une certification) ; test de régression ajouté (2026-12-09).
- [x] Valider les recommandations et points ouverts de la conception (ton retour avant tout code).
- [x] Composant « liste déroulante + étiquettes retirables » (avec repli natif sans JavaScript) pour domaines, secteurs, zones et certifications ; limite de 10 domaines ; dernière entrée « Autre » qui ouvre une zone de texte (`domaines_autres`, `secteurs_autres`, `zones_autres` réutilisés).
- [x] Wizard en 4 étapes plus récapitulatif : Mon profil (avec langues et CV), Mon expertise, Formation et éligibilité, Contact visibilité et règlement ; récapitulatif sans champ, « Modifier » par section.
- [x] Langues avec un niveau en mots simples (Débutant, Moyen, Courant, Maîtrise ; ancien CECRL reconnu et conservé) ; « Nom de la langue » affiché seulement pour « Autre langue » ; plus de superposition des libellés et des listes.
- [x] CV : un seul CV dans le profil consultant, demandé à l'étape 1 et repris comme CV partageable ; remplaçable à tout moment sans validation (carte « Mon CV » du tableau de bord consultant, date de modification visible du Bureau) ; le CV de l'adhésion n'est pas repris ; `cv_document` n'est plus demandé et reste en base pour les profils existants (la gestion affiche `cv_public`, repli sur `cv_document`).
- [x] Éligibilité : seul le dernier diplôme obtenu (repris de l'adhésion) ; retirer « autre diplôme pertinent » et son année ; garder `roster/eligibilite.py`.
- [x] Retirer niveau et années par domaine, et supprimer pour le candidat le workflow « Proposer un terme » (page, lien, message) : « Autre » avec zone de texte le remplace ; `CatalogProposal` et les propositions existantes conservés.
- [x] Catalogue `Certification` à plat (non relié aux domaines), modèle, migration, versionnage comme les autres termes, liste de départ à valider ; lignes répétables dans l'étape expertise ; « Autre certification » avec zone de texte (intitulé, organisme).
- [x] Reprise des données : aucun profil en cours perdu ; textes libres « autres » conservés et réaffichés dans la zone « Autre » ; propositions de termes en attente reprises dans l'onglet « Saisies en Autre » de la gestion.
- [x] Page facultative « Mes expériences » hors parcours de candidature.
- [x] Tests : parcours complet, brouillon repris, profil en cours non régressé, nom de langue masqué hors « Autre », certifications communes à tous les domaines, « Autre » avec zone de texte masquée hors choix, un seul CV demandé, remplacement du CV sans changement de statut, repli de l'écran de gestion sur l'ancien CV.

**Fait et décisions (16a, 2026-12-09)** :
- **Wizard** : 4 étapes plus récapitulatif (Mon profil avec langues et CV ; Mon expertise ; Formation et éligibilité ; Contact, visibilité et règlement ; Récapitulatif sans champ sauf l'envoi). Gabarit `membres/roster/form.html`, lignes `_ligne_langue.html` et `_ligne_certification.html`, script `portals/static/portals/js/candidature.js`. Les champs obligatoires de l'étape sont vérifiés avant de passer à la suivante ; après une erreur du serveur, l'étape concernée s'ouvre. Sans JavaScript, toutes les étapes sont lisibles à la suite et le bouton d'envoi existe.
- **Un seul CV** : `cv_public` est le CV du profil (obligatoire sauf si le profil en a déjà un, ou s'il est validé avec l'ancien CV d'évaluation). `cv_document` n'est plus demandé et reste en base. Carte « Mon CV » sur le tableau de bord du consultant validé (`roster_cv`) : remplacement libre, sans changement de statut, avec date et historique. L'écran de gestion montre le CV du profil, repli sur l'ancien CV, et l'ancien CV à part quand il y en a deux.
- **« Autre »** : la liste déroulante propose « Autre… » qui ouvre la zone de texte (`domaines_autres`, `secteurs_autres`, `zones_autres`, réutilisés). Un domaine écrit en « Autre » suffit pour valider. La page « Proposer un terme » redirige vers la candidature avec un message ; `CatalogProposal` et ses données restent. Plus aucune mention du superadmin.
- **Niveaux** : plus de niveau ni d'années par domaine à la candidature (valeurs déjà déclarées conservées). Les langues gardent un niveau, en mots simples (migration 0023) : l'échelle CECRL est reconnue (A1 et A2 → Débutant, B1 → Moyen, B2 → Courant, C1, C2 et langue maternelle → Maîtrise) et un ancien niveau de même sens n'est pas réécrit. `ConsultantLangue.niveau_declare` accepte les deux échelles et peut être vide (migrations 0021 et 0023). Première lecture erronée de ma part : le niveau avait été supprimé, alors que ce qui devait disparaître était le jargon.
- **Éligibilité** : « autre diplôme pertinent » et son année retirés du formulaire (colonnes conservées). `roster/eligibilite.py` inchangé.
- **Certifications** : modèle `Certification` à plat (migration 0021), 15 certifications de départ (migration 0022, liste de la conception), enregistrées dans l'administration technique en attendant l'écran du lot 16b. Ligne répétable dans l'étape expertise, choix dans la liste ou « Autre certification… » (intitulé libre) ; enregistrement par `sauvegarder_formsets_declarations` (historique et date de modification après validation). Le champ `certification_choix` porte le choix et déduit le lien au catalogue.
- **« Mes expériences »** : la page `roster_repetables` ne garde que les expériences (les certifications se déclarent dans la candidature) ; lien depuis le tableau de bord du consultant validé.
- **Défaut trouvé et corrigé en route** : la page `roster_repetables` plantait à chaque ouverture (relation many-to-many lue sur une instance non enregistrée).
- **Contrôlé dans un vrai Chrome** (sans tête) : 38 vérifications de comportement (étapes, lignes de langues et de certifications, « Nom de la langue » seulement pour « Autre langue », étiquettes, compteur, zone « Autre », récapitulatif, blocage sans champs obligatoires) et captures d'écran des étapes 1, 2 et 5. Les tests Django ne couvrent pas le JavaScript ; ce contrôle a été fait à la main, hors suite de tests.
- **Reste hors suite automatisée** : la revue visuelle sur téléphone réel, et le comportement du JavaScript dans la suite de tests.
- **Non fait, prévu en 16b** : écran de gestion des référentiels et onglet « Saisies en Autre ».

### 16b — Référentiels du roster dans la gestion

Dépend de 16a (catalogue de certifications).

- [x] Écran « Référentiels du roster » par famille : domaines, secteurs, zones, langues, certifications ; ajout, modification (version incrémentée), désactivation, jamais de suppression d'un terme utilisé.
- [x] Onglet « Saisies en Autre » : textes écrits en « Autre » (domaines, secteurs, zones, certifications) regroupés par texte identique avec le nombre de profils, plus les anciennes propositions en attente ; bouton « Créer le terme » ; sans file de demandes à clôturer.
- [x] Accès SUPERADMIN et BUREAU, trace d'audit, entrée dans le menu de gestion.
- [x] Tests d'accès (un consultant ordinaire est refusé) et de versionnage.

**Fait et décisions (16b, 2026-12-09)** :
- Écran `Référentiels du roster` (`backoffice/referentiel_views.py`, gabarits `roster/referentiels.html` et `referentiel_form.html`, menu Administration) : un onglet par famille avec recherche, nombre de profils par terme, ajout et modification ; un onglet « Saisies en Autre ».
- Accès : zone `parametres` (SUPERADMIN, BUREAU, et consultant au mandat Bureau actif) ; COMPTA et consultant ordinaire reçoivent 403.
- Versionnage : la version augmente seulement si un champ versionné change ; le code est stable (déduit du libellé à la création) ; motif obligatoire ; doublon de libellé refusé (casse ignorée). Pas de suppression : la désactivation se fait en décochant « Proposé dans les listes ».
- Trace : journal des données de profil (comme l'administration technique) et `AuditEvent` domaine ROSTER (`referentiel_cree`, `referentiel_modifie`). Un enregistrement sans changement laisse aussi une trace.
- « Créer le terme » : crée le terme actif, sans passer par un formulaire (zone : type « Zone géographique », à préciser ensuite ; certification : organisme repris de la saisie) et accepte les anciennes propositions en attente de même texte. Un texte déjà dans la liste affiche « Déjà dans la liste ».
- Langues : pas de saisie « Autre » regroupée (la langue autre garde son champ propre au profil).

### 16c — Autres formulaires prioritaires

- [x] Connexion et récupération d'accès.
- [x] Inscription membre et pourvoyeur.
- [x] Profil membre et profil pourvoyeur.
- [x] Appel à mission (wizard).
- [x] Retirer les classes redondantes de `forms.py` au passage.

**Fait et décisions (16c, 2026-12-09)** :
- **Connexion, récupération d'accès, inscriptions** : ces pages sont celles du site public et ont leur propre système (classes `field`, `input`, `btn--primary`, composant `web_public/components/form_field.html`, déjà libellé, obligatoire, aide, erreur). Elles ne passent pas par le moteur de rendu des espaces connectés, qui s'appuie sur DaisyUI : les migrer casserait leur mise en page sans gain. Rien à changer côté gabarit ; seules les classes DaisyUI mortes du formulaire d'inscription pourvoyeur ont été retirées (le mélangeur `DesignSystemFormMixin` pose déjà la classe publique). Les classes `input` posées par ce mélangeur et par `CustomSetPasswordForm` restent : elles sont le mécanisme du système public.
- **Profil membre** (`edit_profile.html`) et **profil pourvoyeur** (`settings.html`) : cartes de section (photo, identité, téléphones ; organisation, contact), `as_field_group`, barre d'actions commune, erreurs sous le champ ; libellés portés par les formulaires (accents corrigés : Nationalité, Pays de résidence).
- **Appel à mission** : 5 étapes (la dernière est le récapitulatif, avec l'envoi) ; visibilité en libellés courts « Public » / « Privé » dont l'explication s'affiche sous la liste et change avec le choix ; la date limite précède la visibilité. Gabarit en `amee-page`, une carte de section par étape, champs par le composant commun ; libellés et aides (visibilité, date limite) portés par `MissionCreateForm`. Le script des étapes et du récapitulatif est inchangé (mêmes identifiants).
- **Classes retirées** : `missions/forms.py::MissionCreateForm`, `memberships/forms.py::MemberEditForm`, `portals/forms.py::PourvoyeurProfileForm` et `PourvoyeurRegistrationForm`, et la classe `MissionCreateForm` dupliquée et inutilisée de `portals/forms.py`.
- **Volontairement laissé** : `MissionApplicationForm` (candidature à un appel) garde ses classes DaisyUI, car ses gabarits écrivent encore les champs à la main ; il relève du lot 17. Les formulaires du backoffice (`backoffice/forms.py`, `cms/forms.py`, `tresorerie/forms.py`) aussi.
- **Non contrôlé** : rendu visuel dans un navigateur de ces trois écrans (tests Django seulement).

## Lot 17 — Pages : cartes, sections, listes

Conception : [charte-pages-formulaires.md](docs/conception/charte-pages-formulaires.md). Dépend de 15.

- [x] Cartes d'articles et de galeries : image au ratio 16/9 fixe, visuel de remplacement, hauteur égale par ligne. **Inclut la liste des articles de l'espace connecté** (vue « Liste » : l'image n'a pas de cadre carré, le titre, la description et le bouton ne sont pas alignés ; vue « Cartes » aussi) : miniature dans un cadre à ratio fixe, titre, extrait, métadonnées, action sur une grille stable (retour du 2026-12-09).
- [x] Barre de filtres d'en-tête de page (liste déroulante, recherche, bouton « Filtrer ») : composant commun, libellés au-dessus alignés, hauteur identique, retour à la ligne propre sur téléphone ; à appliquer à « Missions et invitations », « Articles », « Ressources », « Opportunités » et aux listes du backoffice (retour du 2026-12-09 : champs et boutons de hauteurs différentes, libellés sur deux lignes qui décalent les champs).
- [x] Pages brutes (texte sur le fond) mises en cartes de section : les 82 gabarits de contenu des espaces et du backoffice sont dans le conteneur `amee-page` (en-tête de page, formulaires seuls et textes seuls en cartes de section). Un test l'impose. Les pages longues déjà en cartes DaisyUI gardent leurs cartes ; un reste de classes ad hoc dans les sous-blocs est à reprendre avec la revue visuelle.
- [x] Listes du backoffice en variante compacte (`table-compact` sur les 24 gabarits qui ont un tableau).
- [x] Tableaux de bord en cartes et tuiles (accueil du membre, du pourvoyeur, du Bureau, de la trésorerie). Le tableau de bord des contenus du backoffice (indicateurs en tuiles, états vides) est repris.
- [x] États vides avec l'action utile : espaces connectés (articles, ressources, opportunités, galeries, accueil du membre) et lignes « vide » de tous les tableaux du backoffice (composant `ui/etat_vide.html` dans la cellule ; action « Rédiger… », « Créer… » quand une création existe). Non contrôlé : rendu dans un navigateur.

## Lot 18 — Navigation du pourvoyeur

Conception : [navigation-pourvoyeur.md](docs/conception/navigation-pourvoyeur.md). Dépend de 13.

- [ ] Menu en blocs : Besoin, Suivi, Échanges, Aide, avec pastilles.
- [ ] Éclater « Missions et invitations » : Invitations, Missions ; candidatures dans la fiche de l'appel à mission.
- [ ] « Trouver un consultant » : onglets Annuaire et Mes mises en relation.
- [ ] Action « Inviter » depuis la fiche d'un appel et d'un consultant.
- [ ] Libellés et statuts en français courant (plus de « EN ATTENTE », « SANS SUITE »).
- [ ] Tableau de bord orienté actions.
- [ ] Compte restreint : toutes les entrées visibles, boutons d'action désactivés avec la raison.
- [ ] Test de vocabulaire : « collaboration » et « demande de contact » absents de l'écran.

## Lot 19 — Messagerie : démarrer depuis la personne

Conception : [messagerie.md](docs/conception/messagerie.md). Dépend de 14 et 18.

- [ ] Bouton « Écrire » (ou « Demander une mise en relation ») sur fiche consultant, annuaire, réseau, mises en relation, fiche d'appel, invitation, mission.
- [ ] Bouton « Nouveau message » dans la messagerie, avec recherche parmi toutes les relations acceptées.
- [ ] Une candidature reçue vaut accord de contact pour cet appel.
- [ ] Conversations en lecture seule avec la raison affichée (privé, bloqué, restreint).
- [ ] État vide avec les liens utiles.
- [ ] Pas d'indicateur « en ligne » ni « vu à ».

## Lot 20 — Contenus et publication du backoffice

Conception : [contenus-publication.md](docs/conception/contenus-publication.md). Dépend de 15.

- [x] Bouton « Nouveau » (Article, Opportunité, Ressource, Galerie, Vidéo) sur la page et sur chaque onglet.
- [x] Onglets par famille, recherche par titre sur l'ensemble, compteurs devenus filtres.
- [x] Badges d'état (Brouillon, Programmé, Publié) et d'audience (Public, Membres) sur les quatre familles.
- [x] Actions nommées Voir, Modifier, Supprimer partout.
- [x] Retirer « Opportunité », « Appel » et « Partenariat » des types d'article à la création ; les articles existants restent affichés.
- [x] Aperçu avant publication (articles, opportunités).
- [x] Publication programmée étendue aux opportunités et ressources (second temps).
- [x] « Gouvernance » (mandats, fonctions) hors du module de contenu.

**Fait et décisions (lot 20, 2026-12-10)** :
- **Une seule page « Contenus et publications »** (`backoffice/cms_contenus.py`, gabarit `cms/contenus.html`) : onglets Tout, Articles, Opportunités, Ressources, Galeries, Vidéos avec compteurs ; les listes de chaque famille sont cette même page ouverte sur son onglet (les adresses `bo_articles_list`, `gallery_list`, etc. sont conservées). Recherche par titre sur l'ensemble (onglet « Tout ») ou sur la famille, filtres d'état et d'audience, filtre de type pour articles, opportunités et ressources. Les compteurs du haut sont des raccourcis de filtre (Brouillons, Programmés). Chaque famille a un lien « Retour aux contenus et publications ».
- **« Nouveau » est un menu déroulant** de cinq entrées : les quatre prévues plus **Vidéo** (famille ajoutée depuis la conception).
- **Mêmes mots partout** : états Brouillon, Programmé, Publié ; audiences Public, Membres ; actions Voir, Modifier, Supprimer (suppression vers la corbeille, avec confirmation). Les articles, galeries et vidéos sont toujours « Public ».
- **« À la une » dans la liste** pour les articles, les galeries (champ `is_featured`) et les vidéos : un interrupteur par ligne.
- **Publication programmée pour les trois familles qui ont une date** : une règle commune (`SoftDeleteQuerySet.visibles()`) = publié et date passée ou vide. Les articles étaient en réalité jamais publiés à leur date (seul un nouvel enregistrement le faisait) : corrigé. Un brouillon ne se publie plus tout seul. Les opportunités reçoivent une date de publication, les ressources un état « publiée » et une date. La migration 0014 garde ce qui est visible aujourd'hui visible. Le champ « Publication forcée » du formulaire d'article disparaît (colonne conservée, sans effet).
- **Types d'article** : « Opportunité », « Appel » et « Partenariat » ne sont plus proposés à la création ; un article existant de ces types les garde et reste affiché.
- **Aperçu** (articles et opportunités) : rendu public, bandeau « Aperçu », jamais indexé, sans compter de lecture ; bouton sur la fiche et dans le formulaire.
- **Gouvernance** : gabarits déplacés de `cms/governance/` vers `backoffice/gouvernance/` ; entrée de menu séparée déjà en place.
- **Liste** (retour du Bureau) : colonne « Type » avec icône et famille ; état en pastille de couleur sous le titre ; date, détail et audience sur trois lignes ; actions Modifier et Supprimer en icônes ; la ligne entière ouvre la fiche (une vidéo, qui n'en a pas, ouvre sa modification).
- **Fiches de contenu homogènes** (article, opportunité, ressource, galerie) : même en-tête (`_etiquettes_fiche.html`) et même barre d'actions (`_actions_fiche.html`) : « ← Retour » en texte, puis Modifier, Aperçu (articles et opportunités) et Supprimer.
- **Non contrôlé** : l'ouverture du menu « Nouveau » dans un navigateur sur téléphone.

## Lot 21 — Groupe de gestion

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md). Dépend de 13. Migration de données.

- [ ] Accès de gestion séparé de `role` et du mandat du Bureau ; `acces_gestion(user)` en dépend.
- [ ] Trois rôles de gestion (SUPERADMIN, BUREAU, COMPTA) avec description courte affichée.
- [ ] Un SUPERADMIN du groupe ajoute ou change le rôle des autres ; chaque changement est journalisé.
- [ ] Migration des comptes de gestion actuels.
- [ ] Commande `seed_groupe_gestion` créant les quatre personnes (un SUPERADMIN, deux BUREAU, un COMPTA) ; adresses dans le seed seulement, mot de passe jamais en dur.
  - **À respecter** : les adresses des membres du Bureau actuellement dans les seeds ne sont pas leurs vraies adresses (voir lot 24). Ce seed lit les adresses depuis **une seule constante partagée** avec `seed_members_be` et `seed_board_membership`, pour que le remplacement du lot 24 se fasse en un seul endroit. Les seeds retrouvent les personnes par leur adresse : un changement d'adresse doit rester cohérent entre les trois.
- [ ] Mettre à jour `backoffice/management/README.md`.
- [ ] Tests : une personne du groupe garde son espace consultant ; un consultant ordinaire ne voit jamais la gestion.

## Lot 22 — Profil privé et visibilité

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md). Dépend de 14 et du cadrage 23. Migration de données.

- [ ] Réglage unique visible / privé, consentement horodaté à l'inscription (texte de la règle du réseau à valider).
- [ ] Comptes existants : visibles par défaut, sans nouveau consentement.
- [ ] Profil privé exclu de l'annuaire, du roster, des recherches et des invitations ; un consultant privé ne peut recevoir ni invitation ni mission.
- [ ] Le pourvoyeur ne voit que des consultants visibles, jamais les membres.
- [ ] Registre (contacts acceptés + conversations ouvertes) : seul le registre peut écrire à un profil privé.
- [ ] Message permanent sur le tableau de bord, avec « Rendre mon profil visible ».
- [ ] Le Bureau voit les profils privés, avec trace de chaque consultation dans l'audit.
- [ ] Remplace `publication_publique` : migration et nettoyage des usages.
- [ ] Tests d'opacité sur chaque liste de personnes (à ne pas régresser).

## Lot 23 — Cadrage des modèles d'identité (étude avant code)

Conception : [identite-visibilite-acces.md](docs/conception/identite-visibilite-acces.md). À faire avant la partie identité du lot 22.

- [ ] Inventaire des champs de `User`, `Membership` et `ConsultantProfile` : doublons, lieu de l'identité de base, champs à masquer.
- [ ] Proposition de répartition cible et de migration, validée par toi avant tout code.
- [ ] Résultat noté sous le lot ; éventuellement de nouveaux lots issus de l'étude.

## Lot 24 — Reversement documentaire

Dernier lot, une fois les autres livrés.

- [ ] Mettre à jour [membre-consultant](docs/parcours/membre-consultant.md), [bureau-et-roles](docs/parcours/bureau-et-roles.md) et [pourvoyeur-client](docs/parcours/pourvoyeur-client.md) d'après les décisions.
- [ ] Reverser les composants et règles de formulaires dans la [charte des espaces connectés](docs/charte-ui/charte-espaces-connectes.md).
- [ ] Mettre à jour [docs/vocabulaire.md](docs/vocabulaire.md) (Invitations, Missions, Mes mises en relation).
- [ ] Marquer les documents de `docs/conception/` « livré » ou les retirer.
- [x] **Adresses e-mail des seeds** (revu le 2026-12-10, décision) : **ne pas remplacer les adresses dans les seeds**. Les seeds ne servent qu'aux tests locaux ; les vrais membres ont leurs propres comptes (importés de l'ancienne base ou créés par inscription), et quelqu'un qui a oublié son mot de passe le réinitialise par « Mot de passe oublié ». Remplacer les adresses n'aurait presque aucun effet et risquerait de créer des doublons. À la place, **précautions** (faites) : `seed_members_be` exige `--confirmer-production` hors développement ; `rapport_base` signale les comptes restés en `@amee.com` (domaine qui n'est pas le nôtre : un e-mail y partirait chez un inconnu) ; checklist, attentions et README mis à jour. **À vérifier sur le serveur** : `python manage.py rapport_base` ; s'il signale des comptes en `@amee.com`, corriger leur adresse dans le backoffice ou les désactiver.
  - Concerne `seed_members_be.py`, `seed_board_membership.py`, le seed du groupe de gestion (lot 21) et `amee/test_securite.py`.
  - Préférer **une constante unique** importée par les trois seeds, plutôt que trois listes à tenir à jour.
  - Les comptes déjà créés en base avec les anciennes adresses doivent être **mis à jour, pas recréés** : les seeds retrouvent les personnes par adresse, et un seed relancé avec de nouvelles adresses créerait des doublons sans lien avec leurs adhésions, cotisations et fonctions du Bureau. Prévoir une commande ou une étape de reprise avec simulation par défaut (comme `reprise_donnees_importees`), puis `rapport_base` pour vérifier.
  - Aucun e-mail ne doit partir à cette occasion (changement d'adresse sans notification).

## Lot 25 — Performance : revue et optimisation

**Addendum (2026-12-10) — cadrage** : le site reçoit un petit trafic jusqu'au 17 décembre 2026 ; seuls le **site public** (accueil, publications, médiathèque) et le **CMS** sont utilisés, les espaces membre et pourvoyeur ne le sont pas encore. Ce lot se limite donc au site public, avec des moyens réalistes : mesurer, supprimer le superflu, compresser, corriger ce qui est mesuré lourd. Les requêtes du backoffice et des espaces connectés sont un **second temps**, hors de ce lot.

Numéro hors de l'ordre des dépendances : sans lien avec les lots 18 à 24. Commencer par **mesurer** (Lighthouse ou PageSpeed sur l'accueil, les publications et la médiathèque, en mobile) avant de modifier quoi que ce soit.

- [x] **Image du bandeau d'accueil** (fait le 2026-12-10) : `web_public/static/images/home_hero.jpg` pèse **5,6 Mo** (6048 × 4024 px) alors qu'elle s'affiche en fond à 35 % d'opacité. La réduire (environ 1920 px de large, WebP ou JPEG progressif, moins de 200 Ko), prévoir une version plus petite pour le téléphone (`srcset`), `fetchpriority="high"` sur cette image et pas de chargement différé.
- [x] **Toutes les images du site** (miniatures préparées en arrière-plan, images de `static/` toutes sous 300 Ko, test de garde) : contrôler le poids des images du dossier `static/` et des images téléversées (articles, galeries, vignettes) ; redimensionner et recompresser à l'envoi (largeur maximale, WebP), `width` et `height` explicites pour éviter les sauts de mise en page, `loading="lazy"` sous la ligne de flottaison.
- [x] **Fichiers statiques** (voir « Mesures et décisions ») : compression (gzip/brotli) et en-têtes de cache longs sur `/static/` (déjà versionnés par `static_v`), polices préchargées, CSS et JS inutilisés retirés.
- [x] **Requêtes** (site public) : `select_related` / `prefetch_related` et nombre de requêtes de l'accueil, des publications, de la médiathèque et des listes du backoffice (test de plafond de requêtes par page).
- [x] **Cache fichier (`FileBasedCache`)** — **non retenu pour l'instant** (voir « Mesures et décisions »), conception conservée ci-dessous pour plus tard : pour les pages publiques coûteuses (accueil, publications, médiathèque) et les compteurs : dossier hors du code et hors `media/`, durée de vie courte (`TIMEOUT`), plafond d'entrées (`MAX_ENTRIES`), **invalidation à chaque publication, modification, suppression ou restauration d'un contenu** (signaux), jamais de cache pour une page connectée ni pour un aperçu, commande `vider_cache` (appelée aussi par `deployer.sh`). Tests : un contenu modifié ou dépublié disparaît tout de suite du site public.
- [x] Mesure avant / après notée sous le lot (poids de page, temps d'affichage du bandeau, nombre de requêtes).

**Fait (2026-12-10)** :
- Bandeau d'accueil : `home_hero.jpg` (5,6 Mo) remplacé par `home_hero-1440.jpg` (216 Ko) et WebP 720 / 1440 px (56 / 225 Ko), balise `<picture>`, `fetchpriority="high"`. `home_logo_2.jpg` (**23 Mo**, référencé nulle part) supprimé.
- Images du CMS : déjà réduites à 1600 px et recompressées à l'envoi ; les miniatures (96 et 640 px) se préparent maintenant **en arrière-plan juste après l'envoi** (`cms/signals.py`, `amee/thumbnails.py`) au lieu de la première visite ; en attendant, la page sert l'image d'origine. Décodage JPEG réduit (`draft`), plus rapide. Réglage `MINIATURES_ARRIERE_PLAN` (désactivé en test). Images déjà en ligne : `python manage.py regenerer_miniatures`.
- Titres et textes copiés d'un réseau social en « gras » Unicode (𝐀𝐬𝐬𝐞𝐦𝐛𝐥é𝐞) : remis en lettres ordinaires à l'enregistrement (`amee/texte.py`) et sur les contenus existants (migration `cms.0016`).

**Mesures et décisions (2026-12-10)** — mesure faite en local avec les contenus réels, sans cache, pages vues en anonyme :
- **Le vrai poids n'était pas dans le code mais dans les fichiers** : un clip de 30 Mo (couverture d'album) était lu **automatiquement** et téléchargé à chaque visite de l'accueil, des publications et de la médiathèque (30,6 Mo de 31 Mo au total par page). Les cartes n'affichent plus qu'une **image fixe** du clip (`preload="metadata"`, `#t=0.5` : seul le début du fichier est lu, à condition que le fichier soit en « faststart », ce que fait la conversion ffmpeg) ; ni lecture automatique, ni boucle, ni survol. Le clip ne se lit qu'au clic, dans le lecteur. Hors vidéo, une page pèse environ 0,5 Mo : miniatures de 40 à 65 Ko, CSS de 46 Ko, polices de 70 Ko.
- **Requêtes** (ton intuition était juste pour l'accueil et la médiathèque, pas pour les publications) : accueil 15 → **7**, médiathèque 12 → **4**, publications 7 (inchangé). La cause : le nombre de photos de chaque album était demandé album par album ; il est calculé en une fois (`nb_photos`). Test de garde : le nombre de requêtes ne dépend plus du nombre d'albums.
- **Temps de calcul** : 10 à 40 ms par page une fois chauffée (premier appel 180 ms). À ce niveau un cache de pages gagnerait peu et ajouterait un risque (page vue par un visiteur servie à un autre : jeton CSRF des formulaires, contenu dépublié encore visible). **Décision : pas de `FileBasedCache` pour le trafic attendu.** À rouvrir si les mesures en production dépassent 300 ms par page ; conception (durée courte, invalidation sur publication/modification/suppression, jamais pour une page connectée ou un aperçu, commande `vider_cache`) :
- **Fichiers statiques** : le site public ne charge que `amee.css`, quatre polices, quatre petits scripts et le logo (moins de 0,3 Mo en tout). FontAwesome, Lucide et l'application Tailwind (`theme/`) ne servent qu'aux espaces connectés et au backoffice : rien à retirer pour le public. Supprimés : `home_logo_2.jpg` (23 Mo, inutilisé) et l'ancien bandeau de 5,6 Mo. **Compression et durées de cache Apache** : **non appliqués** (décision du 2026-12-10, pas de modification du serveur pour ce trafic) ; procédure gardée dans [docs/deploy/performance.md](docs/deploy/performance.md).
- **Reste, second temps** : requêtes du backoffice et des espaces connectés ; `width`/`height` sur toutes les cartes ; mesure en production (PageSpeed mobile) ; en-têtes Apache si la mesure le justifie.

## Lot 26 — Messages reçus par le formulaire de contact

Livré le 2026-12-10 (hors de l'ordre des dépendances). **Périmètre volontairement réduit** (précisé le 2026-12-10) : le Bureau doit seulement **voir** les messages écrits depuis le formulaire de contact du site et **suivre** lesquels ont été traités. On ne répond pas aux messages depuis l'application, on ne lit pas la boîte `contact@`, il n'y a pas de messagerie : les réponses se font comme aujourd'hui, par e-mail, depuis la boîte habituelle. Aujourd'hui un message n'existe que dans cette boîte : rien n'est gardé dans l'application, personne ne voit combien de messages sont arrivés ni lesquels attendent.

Le formulaire (prénom, nom, e-mail, téléphone facultatif, objet en liste, message de 15 à 5 000 caractères) est déjà prêt à alimenter cette page.

- [x] Enregistrer chaque message du formulaire en base, **en plus** de l'e-mail actuel (qui reste le filet de sécurité) : prénom, nom, e-mail, téléphone, objet, message, date et état. Un message écarté par le contrôle anti-abus n'est jamais enregistré.
- [x] Nouvelle entrée du menu **CONTENUS ET COMMUNICATION**, avant « Newsletter », nommée **« Messages reçus »**, avec une pastille indiquant le nombre de nouveaux messages.
- [x] Liste des messages, le plus récent d'abord : nom, objet, date, extrait ; pastille **« Nouveau »** sur ceux qui n'ont jamais été ouverts ; filtre par état et par objet ; recherche par nom ou adresse.
- [x] Fiche d'un message : prénom, nom, e-mail (lien pour écrire), téléphone, objet, message en entier, date. L'ouvrir le fait passer de « Nouveau » à « Lu ».
- [x] Bouton **« Marquer comme répondu »** (et pour revenir en arrière) : l'état « Répondu » s'affiche sur la liste, avec qui l'a marqué et quand. C'est un simple repère de suivi pour le Bureau ; l'application n'envoie rien.
- [x] Accès réservé à la gestion, comme les autres pages du Bureau ; aucun message n'est visible d'un compte non autorisé.
- [x] Vie privée : phrase sous le formulaire (« vos informations servent uniquement à vous répondre »), durée de conservation réglable dans les paramètres (ex. 24 mois, purge avec les autres données anciennes), politique de confidentialité mise à jour ; suppression possible d'un message à la demande de la personne.
- [x] Tests : message enregistré, anti-abus (rien d'enregistré), pastilles (menu et liste), passage Nouveau → Lu → Répondu, droits d'accès, purge.
- [x] Textes de la page en français courant, sans vocabulaire technique (voir la section « avant de remettre l'outil à l'équipe »).

Pas dans ce lot (écarté pour l'instant) : répondre depuis l'application, lecture de la boîte `contact@` par IMAP, inscription à la newsletter proposée au contact, pièces jointes.

**Fait et décisions (lot 26, 2026-12-10)** :
- **Enregistrement avant l'e-mail** : le message est gardé dès que le contrôle anti-abus est passé, puis l'e-mail part comme avant. Si l'envoi de l'e-mail échoue, le visiteur voit tout de même la confirmation (son message est reçu et visible du Bureau ; lui demander de réessayer créerait des doublons) et l'erreur est journalisée.
- **Page « Messages reçus »** (menu CONTENUS ET COMMUNICATION, avant « Newsletter », pastille du nombre de nouveaux) : onglets Tous / Nouveaux / Lus / Répondus avec compteurs, recherche, filtre par objet, pagination, ligne cliquable. Ouvrir la fiche passe « Nouveau » à « Lu » ; « Marquer comme répondu » enregistre qui et quand ; « Remettre à traiter » revient en arrière ; suppression avec confirmation. Accès : la gestion (`bureau`), comme les autres pages de contenu ; aucun nouveau système de droits (le lot 21 reste à traiter à part).
- **Spam à la place de « supprimer »** : le bouton principal d'un message est « Signaler comme spam ». L'adresse de l'expéditeur est bloquée (table `ExpediteurBloque`) : ses prochains messages reçoivent la même réponse qu'un envoi normal mais sont ignorés (rien d'enregistré, aucun e-mail). Tous ses messages passent dans l'onglet **« Spams »** (avec compteur), absent de « Tous » et du compteur du menu. Depuis cet onglet, « Ce n'est pas un spam : débloquer » rend l'adresse et ses messages. La suppression définitive reste disponible en petit lien (demande d'effacement d'une personne) et ne lève pas le blocage ; la purge supprime les anciens messages mais jamais le blocage.
- **Conservation** : réglage « Messages du formulaire de contact » (24 mois par défaut, rubrique Durées) ; la purge ne supprime que les messages déjà ouverts, jamais un « Nouveau » ; politique de confidentialité et mention sous le formulaire mises à jour.

## À faire avant de remettre l'outil à l'équipe de prise en charge

- [ ] **Retirer le vocabulaire technique des textes que le Bureau lit** (noms de commandes, « tâche planifiée », « cron », chemins de documents). Le Bureau n'a pas à connaître ces mots ; la technique reste dans `docs/`. Textes à reprendre (fait pour la page Newsletter, dont un test garde l'absence de jargon) :
  - Paramètres du site : aide de « Envoi des e-mails » (« commande planifiée… ») et de « Durées de conservation » (`purger_donnees_anciennes`) dans `backoffice/organization_views.py` ; aide du champ « E-mails par passage » dans `web_public/models.py` ;
  - page « File d'envoi des e-mails » (`backoffice/templates/backoffice/courrier/file.html`) : nom de commande `envoyer_courrier_en_file` ;
  - tout nouveau texte écrit pour le Bureau : dire ce que la personne voit et fait, pas comment la machine s'y prend.
- [ ] Relire les libellés « Campagne », « édition », « lot », « passage » dans les pages et e-mails visibles du Bureau : préférer « envoi », « mise en avant », « nouveautés ».

**Mise en avant dans la newsletter — tous les contenus publics** (2026-12-10) : actualités, opportunités publiques, ressources publiques, albums, vidéos (les contenus réservés aux membres, non publiés ou supprimés ne sont jamais proposés). Le bouton « Mettre en avant dans la newsletter » est sur la fiche de chaque contenu **une fois publié et public** (et dans le formulaire d'une vidéo, qui n'a pas de fiche). Seuls les articles et les opportunités ont un suivi « annoncé » : les nouveautés automatiques ne portent que sur eux.

## Mise en conformité de la documentation (adoption du squelette, 2026-12-10)

Adoption en niveau léger, par ajouts seulement : [CLAUDE.md](CLAUDE.md), [rules/CONVENTIONS.md](rules/CONVENTIONS.md), [docs/JOURNAL_DECISIONS.md](docs/JOURNAL_DECISIONS.md), [docs/JOURNAL_INCIDENTS.md](docs/JOURNAL_INCIDENTS.md) (4 fichiers ajoutés, aucun déplacé ni modifié). Ce qui suit est à faire plus tard, sans urgence ; le skill de rédaction (regles-docs) donne la marche.

- [ ] **Relire et confirmer** les paramètres déduits dans rules/CONVENTIONS.md (type de projet, criticité, langue du code, palier de supervision).
- [ ] **Marquer le régime** (profil et régime en en-tête) des documents existants de docs/ : le contrôle du skill les signale tous. Choisir pour chacun : vivant (mis à jour avec le code), opérationnel ou figé daté.
- [ ] Le contrôle du skill signale « <projet> » dans docs/deploy.md et docs/deploy/checklist.md : c'est un emplacement voulu (le dossier du projet sur le serveur), pas une erreur ; rien à corriger, seulement à savoir.
- [ ] Trois liens morts dans backoffice/management/README.md (`../../../docs/...` : un « ../ » de trop, il faut `../../docs/...`).
- [ ] Les fichiers ROADMAP, ARCHITECTURE et SECURITY du squelette ne sont pas créés : leur rôle est tenu par TODO.md, docs/conception/ et docs/deploy/ (correspondance dans CLAUDE.md). Le contrôle les signale absents, c'est voulu.
- [ ] **Écarts connus entre les conventions du modèle et le projet** (à trancher : appliquer ou écarter la règle) : identifiants entiers exposés dans les adresses (la convention dit UUID) ; pas de journaux en JSON ni de point /health ; travail direct sur la branche principale (la convention dit une branche par lot) ; une partie de la logique métier est encore dans les vues (cms_views, organization_views) ; le jargon technique reste à retirer des textes lus par le Bureau (section ci-dessus).
- [ ] Contrôle mécanique : `python scripts/verifier.py <racine> --creation` (dossier scripts/ du skill projet-squelette).

