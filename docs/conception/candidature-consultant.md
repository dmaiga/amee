# Conception : candidature au roster (devenir consultant)

**État : livré (lot 16a), voir [lots livrés](../archive/lots-livres.md).** Remplace le wizard actuel de [form.html](../../portals/templates/membres/roster/form.html) et de `ConsultantApplicationForm`. S'appuie sur [charte-pages-formulaires.md](charte-pages-formulaires.md) (rendu des champs), [identite-visibilite-acces.md](identite-visibilite-acces.md) (visibilité) et les règles d'éligibilité de `roster/eligibilite.py` (inchangées). Origine : remarques de revue du 2026-12-09.

## Constat (état du code)

Le wizard a 5 étapes et demande beaucoup de choses déjà connues ou peu utiles :

| Étape actuelle | Contenu | Problèmes relevés |
|---|---|---|
| 1. Éligibilité et CV | CV d'évaluation, années d'expérience | Le candidat commence par une démonstration d'éligibilité avant de parler de lui. Le CV a déjà été transmis à l'adhésion. |
| 2. Formation | Dernier diplôme (niveau, intitulé, année, en environnement ?), **autre diplôme pertinent** et son année | « Autre diplôme pertinent » n'a pas de sens. Le diplôme principal est déjà demandé à l'adhésion. |
| 3. Profil professionnel | Titre, séniorité, statut, résumé, secteurs, zones | C'est le cœur du dossier, mais il arrive en 3ᵉ. |
| 4. Langues et domaines | Langues avec **niveau CECRL obligatoire**, domaines en **tas de cases à cocher**, domaines hors liste en texte libre | Deux sujets sans rapport dans une étape. Le niveau de langue n'est pas demandé par le cahier des charges. Le nom de la langue s'affiche pour toutes les lignes, et les libellés se superposent aux listes. |
| 5. Coordonnées, visibilité, règlement | **Un deuxième CV** (de partage), LinkedIn, e-mail, téléphone, visibilité, règlement, récapitulatif | Étape fourre-tout. Deux CV de plus après celui de l'adhésion : trois documents pour la même personne. |
| Hors wizard | Page « Certifications et expériences » | **La page plante à l'ouverture** (corrigé le 2026-12-09, test ajouté). Impossible d'ajouter une certification : texte libre, sans liste. |

La demande de proposition de terme (« Le superadmin l'examinera… ») est supprimée : voir « Terme absent de la liste ».

## Principes

1. **Commencer par la personne.** Le profil d'abord, l'éligibilité ensuite : le candidat se présente avant d'être contrôlé.
2. **Ne rien redemander.** Le diplôme de l'adhésion est repris, affiché et modifiable, jamais re-saisi. Le CV de l'adhésion, lui, a servi une seule fois à valider l'adhésion : le profil consultant a son propre CV, unique.
3. **Choisir dans une liste, pas cocher en tas.** Les référentiels (domaines, secteurs, zones, langues, certifications) se choisissent dans une liste déroulante; la sélection s'affiche en étiquettes retirables.
4. **Ne demander que ce qui sert.** Un niveau de langue en mots simples, pas de niveau par domaine.
5. **Un terme absent se dit simplement.** Le candidat choisit « Autre » et l'écrit dans une zone de texte. Aucune demande à envoyer ni à suivre : l'équipe de gestion lit ces mentions et décide, selon sa politique et son temps, d'étoffer la liste ou non.

## Parcours proposé : 4 étapes + récapitulatif

| Étape | Titre | Contenu | Obligatoire |
|---|---|---|---|
| 1 | **Mon profil** | Titre professionnel, niveau de séniorité, situation professionnelle, présentation, **langues parlées** (liste, avec niveau simple), **mon CV** (un seul) | Titre, présentation, au moins une langue, CV |
| 2 | **Mon expertise** | **Domaines** (liste, 10 maximum), **secteurs**, **zones**, **certifications** (liste commune, non liée aux domaines) | Au moins un domaine |
| 3 | **Formation et éligibilité** | Dernier diplôme repris de l'adhésion (niveau, intitulé, année), diplôme en environnement ou domaine connexe ?, années d'expérience | Diplôme, année, années d'expérience |
| 4 | **Contact, visibilité et règlement** | E-mail professionnel, téléphone, LinkedIn, visibilité, acceptation du règlement | Règlement |
| 5 | **Récapitulatif** | Relecture par section avec « Modifier » vers l'étape, bouton « Envoyer ma candidature » | — |

Le récapitulatif ne contient plus aucun champ, sauf l'envoi.

### Détail des choix

**Langues.** Liste de langues avec ajout de lignes, chacune avec un **niveau en mots simples** : Débutant, Moyen, Courant, Maîtrise ou langue maternelle (exemple : Anglais, moyen ; Français, maîtrise). Le champ « Nom de la langue » n'apparaît que pour « Autre langue ». Le mot « travail » et la mention CECRL disparaissent du formulaire. Les niveaux déjà enregistrés (échelle CECRL) sont reconnus et conservés : A1 et A2 valent Débutant, B1 Moyen, B2 Courant, C1, C2 et langue maternelle Maîtrise.

**Domaines, secteurs, zones.** Même composant : une liste déroulante avec recherche; choisir un élément l'ajoute sous forme d'étiquette avec une croix. Limite de 10 domaines, rappelée au fil du choix. Sans JavaScript, le composant se replie sur une liste à choix multiple native. La dernière entrée de la liste est **« Autre »** : elle ouvre une zone de texte « Précisez » (un terme par ligne), affichée **seulement** quand « Autre » est choisi. Elle réutilise les champs existants `domaines_autres`, `secteurs_autres` et `zones_autres`, qui ne sont donc pas supprimés.

**Niveau et années par domaine.** Retirés de la candidature (champs déjà facultatifs, jamais exigés par le cahier des charges).

**Certifications.** Même mécanique que les langues, avec une **liste commune** :
- nouveau référentiel `Certification` (même gestion que les autres termes : version, actif, ordre, synonymes), **à plat, non relié aux domaines**. Les certifications font partie de la panoplie de la personne, quel que soit son domaine : une expertise en systèmes d'information et une certification en gestion de projet apparaissent toutes deux dans son dossier;
- une liste de départ courte, à valider, fournit les certifications les plus courantes pour que la liste ne soit pas vide au lancement;
- champs de la ligne : certification (liste), date d'obtention, date d'expiration (facultative), justificatif privé (facultatif), partage avec les pourvoyeurs;
- **« Autre certification »** ouvre une zone de texte pour l'intitulé (et l'organisme), affichée seulement dans ce cas. Le texte est attaché à la ligne et lu par l'équipe de gestion.

**Terme absent de la liste (domaine, secteur, zone, certification).** Un seul mécanisme : « Autre » avec zone de texte. Le workflow de proposition de terme (`CatalogProposal`, page « Proposer un terme », examen par un superadmin) **n'est plus proposé au candidat** : le lien et la page disparaissent. Le modèle et les propositions déjà envoyées sont conservés (voir plus bas).

**Éligibilité.** On garde le calcul de `roster/eligibilite.py` (option 1 : licence ou plus en environnement et 2 ans; option 2 : 5 ans d'expérience, avec décision du Conseil). Le candidat ne saisit que son **dernier diplôme obtenu** : la ligne « autre diplôme pertinent » et son année disparaissent. Le diplôme de l'adhésion est affiché et modifiable. Le calcul sert d'aide à l'équipe de gestion, qui décide.

**CV.** Deux moments, deux documents, un seul CV dans le profil :

| Document | Usage | Décision |
|---|---|---|
| CV de l'adhésion (`Membership.cv_document`) | Valider l'adhésion, une seule fois | **Reste dans le dossier d'adhésion**, consulté par l'équipe de gestion. Il n'est ni repris ni proposé dans la candidature. |
| **CV du profil consultant** | Évaluation de la candidature, puis transmission aux pourvoyeurs après une mise en relation acceptée | **Un seul CV**, demandé à l'étape 1 (« Mon CV »). Il sert d'abord à l'évaluation, puis de CV partageable. |

- Le candidat n'a en général qu'un CV au moment de s'enrôler : on ne lui en demande donc qu'un. Libellé : « Votre CV. Il sera transmis aux pourvoyeurs après votre accord. Vous pourrez le remplacer à tout moment. »
- **Modifiable librement** après la validation : le consultant remplace son CV depuis son espace (carte « Mon CV » du tableau de bord consultant) sans repasser par une validation. L'équipe de gestion voit la date de modification, comme pour les autres changements du profil.
- Dans le code, `cv_public` devient le CV unique. `cv_document` (CV d'évaluation) n'est plus demandé : il reste en base pour les profils existants, et l'écran de l'équipe de gestion affiche `cv_public`, avec repli sur `cv_document` quand le premier est vide.

**Visibilité.** Reste le choix actuel (nom, prénom, photo visibles des pourvoyeurs connectés) jusqu'au lot 22, qui le remplace par le profil visible ou privé décidé dans [identite-visibilite-acces.md](identite-visibilite-acces.md).

**Expériences détaillées.** Hors du parcours de candidature : page facultative « Mes expériences » accessible après l'envoi (elles ne conditionnent pas l'éligibilité).

## Gestion des référentiels (équipe de gestion)

Aujourd'hui, seuls les superadmins modifient les référentiels, par l'administration technique de Django. Le Bureau doit pouvoir le faire :

- un écran **« Référentiels du roster »** dans la gestion, par famille : domaines, secteurs, zones, langues, **certifications**;
- ajout, modification (la version augmente comme l'impose `CatalogTerm.clean`), désactivation d'un terme (jamais de suppression d'un terme déjà utilisé);
- un onglet **« Saisies en Autre »** : les textes écrits par les candidats dans les zones « Autre » (domaines, secteurs, zones, certifications), regroupés par texte identique (sans tenir compte de la casse), avec le nombre de profils concernés. L'équipe y décide d'ajouter ou non le terme à la liste; le bouton **« Créer le terme »** l'ajoute au référentiel. Sans suivi imposé : c'est une lecture, pas une file de demandes à clôturer;
- accès pour **les trois rôles de gestion** (SUPERADMIN, BUREAU, COMPTA), avec trace d'audit.

Première version : les profils qui ont écrit le texte gardent leur texte jusqu'à leur prochaine modification. Rattacher automatiquement ces profils au nouveau terme est une amélioration ultérieure.

## Données existantes

Aucun profil en cours ne doit se perdre (reprise du lot 3) :
- profils brouillon : les champs retirés (autre diplôme, niveau de langue, niveaux par domaine, textes « autres ») restent en base, non affichés; leur contenu n'est pas supprimé;
- textes libres « autres » existants : conservés, affichés dans la zone « Autre » du candidat et listés dans l'onglet « Saisies en Autre » de la gestion;
- propositions de termes déjà envoyées et non traitées (`CatalogProposal` à examiner) : conservées et reprises dans l'onglet « Saisies en Autre » avec leur libellé, pour ne rien perdre; la page de proposition disparaît pour le candidat;
- profils existants qui ont deux CV : `cv_public` devient le CV du profil; le CV d'évaluation reste consultable par l'équipe de gestion tant que `cv_public` est vide, jamais supprimé;
- profil sans `cv_public` mais avec `cv_document`, candidature non soumise : le candidat est invité à déposer son CV à l'étape 1.

## User stories

- En tant que candidat, je commence par me présenter, pas par prouver mon éligibilité.
- En tant que candidat, je ne retape pas mon diplôme : je vois ce que j'ai déjà donné à l'adhésion. Je dépose un seul CV, et je pourrai le remplacer quand je veux.
- En tant que consultant, je remplace mon CV à tout moment depuis mon espace, sans repasser par une validation.
- En tant que candidat, je choisis mes domaines dans une liste et je vois ma sélection en étiquettes.
- En tant que candidat, j'ajoute mes langues sans avoir à déclarer un niveau.
- En tant que candidat, je trouve mes certifications dans une liste, quel que soit mon domaine, ou j'écris la mienne dans « Autre ».
- En tant que candidat, je relis tout avant d'envoyer et je corrige une section en un clic.
- En tant que membre de l'équipe de gestion, j'ajoute ou corrige un terme du référentiel et je lis ce que les candidats ont écrit en « Autre » pour décider d'étoffer la liste.

## Décisions prises (validées le 2026-12-09)

1. **Quatre étapes plus le récapitulatif**, dans l'ordre profil, expertise, formation et éligibilité, contact et règlement.
2. **Langues dans l'étape « Mon profil »**, séparées des domaines (qui passent à l'étape expertise).
3. **Un seul CV dans le profil consultant**, demandé à l'étape 1, repris comme CV partageable et remplaçable à tout moment sans validation. Le CV de l'adhésion reste dans le dossier d'adhésion.
4. **Même composant liste déroulante et étiquettes** pour domaines, secteurs, zones et certifications, avec « Autre » et une zone de texte à la place des textes libres permanents et du workflow de proposition.
5. **Niveau par domaine supprimé** de la candidature. Le niveau de langue reste, en mots simples (et non en jargon CECRL).
6. **Règlement à l'étape 4**, pas dans le récapitulatif, pour que le récapitulatif reste une simple relecture.
7. **Catalogue de certifications à plat**, non relié aux domaines, avec une courte liste de départ, géré par l'équipe de gestion dans l'écran des référentiels, qui lit aussi les saisies en « Autre ».

## Précisions

- **« Créer le terme » ne rattache pas les profils existants** (première version). Exemple : dix candidats ont écrit « Gestion de la biodiversité » en « Autre ». L'équipe de gestion crée ce terme dans la liste : les dix profils gardent leur texte tel quel, et chacun pourra choisir le nouveau terme à sa prochaine modification. Les rattacher automatiquement viendra plus tard si le besoin se confirme.
- **Qui peut créer un terme :** les trois rôles de gestion (SUPERADMIN, BUREAU, COMPTA).

## Liste de départ des certifications (à ajuster par l'équipe de gestion)

Liste générique, choisie parmi des certifications courantes dans les grandes institutions et les bureaux d'études actifs au Mali et en Afrique de l'Ouest. Elle sert à ce que la liste ne soit pas vide au lancement; l'équipe de gestion l'ajuste ensuite dans l'écran des référentiels, et « Autre » couvre le reste. L'intitulé d'un agrément national est à vérifier par l'AMEE avant la mise en service.

**Gestion de projet**
- Gestion de projet (PMP, PMI)
- Gestion de projet (PRINCE2)
- Gestion du cycle de projet (GCP)
- Suivi-évaluation de projets et programmes (certification)

**Normes et management**
- ISO 14001 : management environnemental
- ISO 45001 : santé et sécurité au travail
- ISO 9001 : management de la qualité
- Auditeur interne ou auditeur principal (ISO 14001, 45001, 9001)

**Environnement, social et sécurité**
- Normes de performance de la SFI (IFC) et cadre environnemental et social de la Banque mondiale
- Évaluation d'impact environnemental et social (formation certifiante)
- Réinstallation involontaire et évaluation sociale (formation certifiante)
- Hygiène, sécurité et environnement (HSE) : NEBOSH ou IOSH

**Outils et marchés**
- Systèmes d'information géographique (SIG : ArcGIS ou QGIS)
- Passation de marchés et procédures des bailleurs (Banque mondiale, BAD, Union européenne)
- Agrément national d'expert ou de bureau d'études en évaluation environnementale (le cas échéant)
