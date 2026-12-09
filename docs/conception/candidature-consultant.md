# Conception : candidature au roster (devenir consultant)

**État : brouillon avec recommandations, à valider.** Remplace le wizard actuel de [form.html](../../portals/templates/membres/roster/form.html) et de `ConsultantApplicationForm`. S'appuie sur [charte-pages-formulaires.md](charte-pages-formulaires.md) (rendu des champs), [identite-visibilite-acces.md](identite-visibilite-acces.md) (visibilité) et les règles d'éligibilité de `roster/eligibilite.py` (inchangées). Origine : remarques de revue du 2026-12-09.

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

Textes à corriger : « Le superadmin l'examinera… » (la proposition de terme est examinée par l'équipe de gestion, pas par un rôle technique).

## Principes

1. **Commencer par la personne.** Le profil d'abord, l'éligibilité ensuite : le candidat se présente avant d'être contrôlé.
2. **Ne rien redemander.** Le diplôme de l'adhésion est repris, affiché et modifiable, jamais re-saisi. Le CV de l'adhésion, lui, a servi une seule fois à valider l'adhésion : le profil consultant a son propre CV, unique.
3. **Choisir dans une liste, pas cocher en tas.** Les référentiels (domaines, secteurs, zones, langues, certifications) se choisissent dans une liste déroulante; la sélection s'affiche en étiquettes retirables.
4. **Ne demander que ce que le cahier des charges demande.** Pas de niveau de langue, pas de niveau par domaine.
5. **Un terme absent se propose, il ne se tape pas en texte libre.** La proposition va à l'équipe de gestion, qui l'ajoute, la fusionne ou la refuse avec motif.

## Parcours proposé : 4 étapes + récapitulatif

| Étape | Titre | Contenu | Obligatoire |
|---|---|---|---|
| 1 | **Mon profil** | Titre professionnel, niveau de séniorité, situation professionnelle, présentation, **langues parlées** (liste, sans niveau), **mon CV** (un seul) | Titre, présentation, au moins une langue, CV |
| 2 | **Mon expertise** | **Domaines** (liste, 10 maximum), **secteurs**, **zones**, **certifications** choisies selon les domaines | Au moins un domaine |
| 3 | **Formation et éligibilité** | Dernier diplôme repris de l'adhésion (niveau, intitulé, année), diplôme en environnement ou domaine connexe ?, années d'expérience | Diplôme, année, années d'expérience |
| 4 | **Contact, visibilité et règlement** | E-mail professionnel, téléphone, LinkedIn, visibilité, acceptation du règlement | Règlement |
| 5 | **Récapitulatif** | Relecture par section avec « Modifier » vers l'étape, bouton « Envoyer ma candidature » | — |

Le récapitulatif ne contient plus aucun champ, sauf l'envoi.

### Détail des choix

**Langues.** Liste de langues avec ajout de lignes, **sans niveau**. Le champ « Nom de la langue » n'apparaît que pour « Autre langue ». Le mot « travail » et la mention CECRL disparaissent du formulaire. Les colonnes de niveau existent déjà en base : elles restent, sans être demandées ni affichées.

**Domaines, secteurs, zones.** Même composant : une liste déroulante avec recherche; choisir un élément l'ajoute sous forme d'étiquette avec une croix. Limite de 10 domaines, rappelée au fil du choix. Sans JavaScript, le composant se replie sur une liste à choix multiple native. Les champs « autres domaines », « autres secteurs » et « autres zones » en texte libre disparaissent : le lien **« Proposer un terme »** les remplace.

**Niveau et années par domaine.** Retirés de la candidature (champs déjà facultatifs, jamais exigés par le cahier des charges).

**Certifications.** Même mécanique que les langues, avec un **catalogue** :
- nouveau référentiel `Certification` (même gestion que les autres termes : version, actif, ordre, synonymes), relié à un ou plusieurs **domaines** d'expertise;
- la ligne propose les certifications des domaines choisis à l'étape 2 (les autres restent accessibles par « Toutes »);
- champs de la ligne : certification, organisme (repris du catalogue), date d'obtention, date d'expiration (facultative), justificatif privé (facultatif), partage avec les pourvoyeurs;
- « Autre certification » ouvre une proposition de terme à l'équipe de gestion; en attendant la réponse, l'intitulé saisi reste attaché au profil, marqué « en attente ».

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
- file des **propositions de termes** : accepter (le terme est créé et rattaché au profil), fusionner avec un terme existant, refuser avec motif; le candidat est prévenu;
- accès pour les rôles de gestion (SUPERADMIN, BUREAU), avec trace d'audit.

## Données existantes

Aucun profil en cours ne doit se perdre (reprise du lot 3) :
- profils brouillon : les champs retirés (autre diplôme, niveau de langue, niveaux par domaine, textes « autres ») restent en base, non affichés; leur contenu n'est pas supprimé;
- textes libres « autres » existants : conservés et listés à l'équipe de gestion comme propositions à traiter, sans les perdre;
- profils existants qui ont deux CV : `cv_public` devient le CV du profil; le CV d'évaluation reste consultable par l'équipe de gestion tant que `cv_public` est vide, jamais supprimé;
- profil sans `cv_public` mais avec `cv_document`, candidature non soumise : le candidat est invité à déposer son CV à l'étape 1.

## User stories

- En tant que candidat, je commence par me présenter, pas par prouver mon éligibilité.
- En tant que candidat, je ne retape pas mon diplôme : je vois ce que j'ai déjà donné à l'adhésion. Je dépose un seul CV, et je pourrai le remplacer quand je veux.
- En tant que consultant, je remplace mon CV à tout moment depuis mon espace, sans repasser par une validation.
- En tant que candidat, je choisis mes domaines dans une liste et je vois ma sélection en étiquettes.
- En tant que candidat, j'ajoute mes langues sans avoir à déclarer un niveau.
- En tant que candidat, je trouve mes certifications dans une liste adaptée à mes domaines, ou je propose la mienne.
- En tant que candidat, je relis tout avant d'envoyer et je corrige une section en un clic.
- En tant que membre de l'équipe de gestion, j'ajoute ou corrige une certification, un domaine ou une zone, et je traite les propositions.

## Recommandations à valider

1. **Quatre étapes plus le récapitulatif**, dans l'ordre profil, expertise, formation et éligibilité, contact et règlement.
2. **Langues dans l'étape « Mon profil »**, séparées des domaines (qui passent à l'étape expertise).
3. **Un seul CV dans le profil consultant**, demandé à l'étape 1, repris comme CV partageable et remplaçable à tout moment sans validation. Le CV de l'adhésion reste dans le dossier d'adhésion.
4. **Même composant liste déroulante et étiquettes** pour domaines, secteurs, zones et certifications, avec « Proposer un terme » à la place des textes libres « autres ».
5. **Niveau par domaine et niveau de langue supprimés** de la candidature.
6. **Règlement à l'étape 4**, pas dans le récapitulatif, pour que le récapitulatif reste une simple relecture.
7. **Catalogue de certifications relié aux domaines**, géré par l'équipe de gestion dans un écran de gestion des référentiels.

## Points ouverts

1. Les certifications sont-elles reliées à **un seul** domaine ou à **plusieurs** ? Recommandation : plusieurs (une certification de type HSE sert plusieurs domaines).
2. Une certification refusée à la proposition : on supprime l'intitulé du profil ou on le garde en « non référencé » ? Recommandation : on le garde, visible de l'équipe de gestion seulement.
