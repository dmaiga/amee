# Cadrage des tableaux de bord — P4

**Statut : étapes 1 à 5 réalisées au 2026-12-06; nouvelle étape 6 ajoutée avant la validation multi-rôle.** Cette étape cadre les statuts, sources de vérité, transitions et historiques; son inventaire est dans [la revue des statuts et transitions](convention-etat-transitions-p4.md). La validation multi-rôle devient l’étape 7.

## Objectif commun

À l’ouverture de son espace, chaque personne devrait pouvoir répondre rapidement à quatre questions :

1. Où en suis-je ?
2. Qu’est-ce qui attend une action de ma part ?
3. Si je ne peux pas agir, de qui ou de quoi est-ce que j’attends la suite ?
4. Où puis-je reprendre cette démarche ?

Les indicateurs de volume restent utiles quand ils conduisent vers une liste ou une action précise. Les compteurs isolés, les données sans explication et les alertes sans prochaine étape sont à éviter. Ne pas afficher de délai de traitement garanti si l’AMEE n’en a pas défini.

## Ce que fait actuellement l’application

### Pourvoyeur d’emploi

- L’accueil montre les missions, les mises en relation en attente, les collaborations confirmées et les retours attendus. Le KPI des missions actives compte maintenant uniquement `Mission.statut="ACTIVE"`.
- Les activités récentes sont tirées de `ContactRequest`, qui relie une mission à un consultant.
- Le tableau de bord met maintenant en avant les mises en relation en attente, les candidatures à examiner et les demandes directes en attente. La vue de suivi les présente dans des blocs séparés.
- La vue de suivi affiche la disponibilité déclarée pour les consultants sollicités, l’état des candidatures et demandes directes, et une action d’examen pour les candidatures `EN_ATTENTE`.
- Le raccourci « Nouvelle mission » est déjà visible. L’accueil ne décrit pas clairement la prochaine action par mission ni qui doit agir ensuite.

### Membre et consultant

- L’accueil distingue l’état de l’adhésion de celui du parcours roster et propose la prochaine étape selon les statuts `BROUILLON`, `SOUMIS`, `VALIDE` ou `REFUSE`.
- La cotisation à jour et sa date d’expiration sont affichées séparément; en cas d’expiration, le tableau indique que le profil roster n’est plus visible et que les ressources réservées sont restreintes.
- Le modèle permet les états d’adhésion `EN_ATTENTE`, `VALIDE`, `REFUSE` et les états roster `BROUILLON`, `SOUMIS`, `VALIDE`, `REFUSE`.
- L’accueil regroupe `ContactRequest.ENVOYE` et `DemandeContact.EN_ATTENTE` dans une file de réponses à donner; il confirme aussi lorsqu’aucune réponse n’est attendue.
- Les missions ouvertes, opportunités, ressources accessibles et actualités publiées sont placées après les informations de situation et les tâches.
- Un membre actif du Bureau peut accéder au backoffice depuis l’espace membre. Le tableau de bord ne présente pas encore clairement le changement de contexte entre membre-consultant et Bureau.

### Bureau

- Le haut du tableau de bord présente les nouveaux incidents, les incidents en suivi et les dossiers roster à examiner, avec des liens vers les listes.
- Les adhésions en attente, les validations roster finales, les dossiers Conseil et ceux en attente de trésorerie sont séparés en files et renvoient vers les listes membres ou roster.
- Les adhésions en attente gardent un libellé neutre : le modèle ne permet pas toujours d’identifier si la prochaine étape revient au Bureau ou à COMPTA.
- Les communications publiées, l’activité personnelle récente et les raccourcis Bureau suivent les files de décision.
- Les repères d’activité (adhésions actives, profils validés, missions/collaborations) et les agrégats financiers restent en bas de page. Le lien **Détails** est affiché seulement pour COMPTA et SUPERADMIN.
- Les listes d’incidents acceptent un filtre par statut; le tableau de bord n’affiche aucun nom de personne assignée.
- **Écart corrigé à l’étape 1 :** le tableau de bord filtrait `Mission.statut="OUVERTE"`, valeur absente des choix du modèle. Il compte maintenant les missions `ACTIVE`.

## Référentiel état → rôle attendu → action

Un élément ne devient « à faire » que si une action appartient au rôle courant. Un état en attente d’une autre personne ou d’un service reste visible comme suivi, mais sans afficher le nom de la personne ni le qualifier de retard.

### Pourvoyeur d’emploi

| Source et état | Rôle attendu / interprétation | Action et destination actuelles | Règle d’affichage proposée |
|---|---|---|---|
| `Mission`: `BROUILLON` | Pourvoyeur; mission non publiée | Continuer ou publier la mission; détail de mission | À faire seulement si les brouillons sont accessibles/reprenables dans l’espace. |
| `Mission`: `ACTIVE` | Mission publiée | Voir la mission; créer `MissionApplication` ou `ContactRequest` vers un consultant disponible | Compter comme mission active. |
| `Mission`: `TERMINEE` / `ANNULEE` | Aucune action générale; un feedback peut rester attendu | Détail de mission ou feedback | Historique, sauf feedback explicitement attendu. |
| `MissionApplication`: `EN_ATTENTE` | Pourvoyeur doit examiner la candidature | Accueil → suivi des collaborations → détail de candidature | Présentée dans le compteur d’accueil et la liste des candidatures; action **Examiner**. |
| `MissionApplication`: `RETENU` | Pourvoyeur a sélectionné le candidat; consultant doit répondre à l’invitation créée sur la même mission | Le pourvoyeur suit la demande dans son tableau des collaborations; le consultant répond dans ses invitations | La sélection crée une `ContactRequest` en attente; elle ne marque pas la collaboration active. |
| `ContactRequest`: `ENVOYE` (créé par le pourvoyeur) | Consultant doit répondre; le pourvoyeur peut relancer sous les règles ci-dessous | Suivi des collaborations, détail de la mission ou relance | « En attente de réponse du consultant depuis… », pas « en retard ». |
| `ContactRequest`: `MISSION_CONFIRME` | Consultant a accepté; collaboration active | Les deux espaces ouvrent le détail de collaboration | Distinguer l’invitation acceptée de la sélection d’une candidature. |
| `DemandeContact`: `EN_ATTENTE` | Consultant doit répondre à une demande directe | Accueil → suivi des collaborations → demandes directes | Présentée comme réponse attendue; pas de bouton Relancer tant qu’aucune règle n’existe pour ce modèle. |
| `ContactRequest`: `MISSION_CONFIRME` | Collaboration en cours | Détail mission / collaboration | Suivi, pas une tâche urgente par défaut. |
| `ContactRequest`: `MISSION_TERMINEE` sans feedback | Pourvoyeur doit transmettre son retour | Formulaire feedback | À faire maintenant; retirer de la file après soumission. |

`MissionApplication` n’a que les choix `EN_ATTENTE`, `RETENU`, `REFUSE` dans son modèle. Les filtres erronés qui cherchaient aussi le statut `TERMINEE` ont été retirés : pour une candidature retenue sur une mission terminée, l’état de fin provient de `Mission.statut`, sans inventer un quatrième état de candidature.

### Membre-consultant

| Source et état | Rôle attendu / interprétation | Action et destination actuelles | Règle d’affichage proposée |
|---|---|---|---|
| `Membership`: `EN_ATTENTE` | Bureau doit examiner le dossier | Mon profil et dossier d’adhésion; côté Bureau, file membres | Montrer « Dossier en cours d’examen »; pas de relance/délai promis. |
| `Membership`: `VALIDE` et date d’expiration ≥ aujourd’hui | Adhésion à jour selon la règle métier (`est_membre_actif`) | Mon profil, paiement et historique | Confirmer « Cotisation à jour » et prochaine date utile. |
| `Membership`: date d’expiration passée/absente, ou `REFUSE` | Membre doit suivre la suite indiquée par l’association | Mon profil / page d’adhésion | Expliquer l’accès réellement affecté et proposer l’action validée par l’AMEE; ne pas inférer un paiement à faire si le parcours ne l’offre pas. |
| `ConsultantProfile`: `BROUILLON` | Membre doit compléter son dossier | Continuer la candidature au roster | À faire si le membre souhaite devenir consultant. |
| `ConsultantProfile`: `SOUMIS` | Bureau évalue | Suivi du dossier roster | « En attente du Bureau »; pas de retard sans délai fixé. |
| `ConsultantProfile`: `VALIDE` | Consultant peut gérer son profil et sa disponibilité | Profil et disponibilité roster | Séparer de l’adhésion; accès consultant dépend aussi de l’adhésion active. |
| `ConsultantProfile`: `REFUSE` | Membre peut corriger ou demander un réexamen si proposé | Détail roster / réexamen | Montrer le motif et seulement les actions permises par le dossier. |
| `ContactRequest`: `ENVOYE`, consultant destinataire | Consultant doit accepter ou refuser une sollicitation liée à une mission | Liste et détail des sollicitations | Action à faire; la carte doit distinguer invitation client et demande de contact directe. |
| `DemandeContact`: `EN_ATTENTE` | Consultant doit accepter ou refuser l’accès direct demandé | Liste « Mises en contact », réponse accept/refuse | Action à faire; afficher l’ancienneté sans la qualifier de retard. |
| `DemandeContact`: `ACCEPTEE` | Aucun traitement obligatoire; accès accordé, révocable par le consultant | Historique des mises en contact | Suivi, pas une action à faire. |

**Règle harmonisée à l’étape 1 :** une adhésion est active si `statut="VALIDE"` et si `date_expiration` est aujourd’hui ou dans le futur. Les contrôles d’accès aux espaces membre/consultant, au roster, aux ressources réservées et aux documents de mission accessibles aux membres s’appuient désormais sur cette même règle.

### Bureau

| Source et état | Rôle attendu / interprétation | Destination actuelle | Règle d’affichage proposée |
|---|---|---|---|
| `Membership`: `EN_ATTENTE` | Étape en cours; service attendu pas toujours modélisé | Liste membres filtrée par statut | Libellé neutre « Adhésions en attente d’étape »; ne pas imputer automatiquement la tâche au Bureau. |
| `ConsultantProfile`: `SOUMIS` + décision `NON_EVALUEE` ou motif de réexamen | Bureau doit examiner | Liste et détail du roster soumis | Compter parmi les dossiers à examiner/réexaminer. |
| `ConsultantProfile`: `SOUMIS` + éligible + adhésion active | Bureau doit terminer la validation du profil | Liste et détail du roster soumis | File « Validation finale Bureau ». |
| `ConsultantProfile`: décision `SOUMIS_CONSEIL` | Conseil attendu | Liste et détail du roster soumis | File d’attente du Conseil, sans nom assigné. |
| `ConsultantProfile`: éligible + adhésion absente ou inactive | COMPTA / trésorerie attendue pour l’adhésion | Liste roster; puis circuit membres/trésorerie | Suivi séparé de la décision Bureau. |
| `IncidentReview`: `OUVERT`, `ENQUETE`, `ANALYSE` | Bureau ou rôle habilité suit l’incident | Liste des incidents | Distinguer « nouveau » (`OUVERT`) d’un suivi en cours; seul un incident ouvert n’est pas l’ensemble des dossiers actifs. |
| `DemandeContact`: tout statut | Bureau consulte le suivi, notamment les abus | Vue des demandes de contact | Compteur/liste filtrée avec visibilité selon les droits; ne montrer aucun nom assigné sur l’accueil. |
| Paiements / transactions | COMPTA, SUPERADMIN | Espace Finance | Les chiffres de synthèse restent visibles selon la décision; seul **Détails** mène à Finance et est réservé aux rôles habilités. |

Les destinations Bureau incluent le tableau des membres, le roster, les incidents, les demandes de contact, les actualités et la newsletter. Le tableau de bord révisé pointe vers ces destinations; les filtres de statut sont pris en charge pour les membres, le roster et les incidents. La page **Demandes et signalements** réunit les demandes directes et incidents avec des filtres indépendants et reste protégée par l’accès Bureau.

### Avancement de l’étape 4 — Bureau

- Remplacement des panneaux de compteurs historiques par une hiérarchie « priorités → décisions et attentes → communications/activité/raccourcis → repères ».
- Les dossiers incidents actifs et les sous-files roster ont des compteurs contextualisés et des destinations directes.
- Les communications publiées et les notifications récentes du compte courant sont regroupées sur l’accueil.
- L’agrégat financier reste visible à tous les profils autorisés au tableau de bord; **Détails** reste réservé à COMPTA et SUPERADMIN.
- Les listes complètes existent derrière les raccourcis. Le suivi des demandes directes et des signalements est maintenant réuni dans une vue Bureau filtrable.

### Avancement de l’étape 5 — Relier les écrans

- **Implémenté :** retenir une candidature crée une invitation de mission `ContactRequest` en attente; l’acceptation par le consultant active la collaboration et partage les coordonnées selon le fonctionnement existant.
- **Implémenté :** les candidatures, invitations, demandes directes d’accès aux coordonnées et collaborations affichent des statuts distincts, leurs prochaines étapes et des destinations adaptées. Les filtres client sont séparés par type de parcours.
- **Implémenté :** les décisions de candidature sont envoyées en POST protégé CSRF; les liens consultant retournent vers le détail d’invitation ou de collaboration correspondant.
- **Implémenté :** la clôture d’une mission clôture aussi ses collaborations actives; la candidature garde son statut `RETENU`, tandis que la fin reste portée par la mission et la mise en relation. Les anciennes candidatures `TERMINEE` sont normalisées vers `RETENU` par migration.
- **Implémenté :** la page Bureau regroupe les demandes directes et les signalements d’incident, avec filtres indépendants et contrôle d’accès Bureau.
- Les données de candidature et de mise en relation restent dans leurs modèles actuels et sont rapprochées par mission et consultant; l’étape n’ajoute pas de nouveau modèle.

## Règles communes de délai et de relance

- Aucun délai officiel de réponse n’est défini pour les décisions du Bureau, les réponses des consultants ou celles des membres. L’interface peut afficher **« en attente depuis… »**, mais ne doit pas afficher **« en retard »** ni calculer une échéance fictive.
- Pour le membre-consultant, remplacer la promesse « aucune action en retard » par un état vérifiable : **« X réponses à donner »** ou **« Aucune réponse ne vous attend »**. Cet indicateur ne concerne que les demandes réellement adressées au consultant.
- Une `ContactRequest` au statut `ENVOYE` peut être relancée par le pourvoyeur. Le serveur autorise une première relance immédiatement et les suivantes au plus tôt 48 heures après la précédente. Aucun délai minimal initial n’est appliqué.
- La liste réactive maintenant le bouton après 48 heures et l’action est envoyée en POST protégé par CSRF; le serveur conserve son contrôle d’intervalle.
- Une `DemandeContact` directe ne possède pas de mécanisme de relance. Après refus/retrait, la création d’une nouvelle demande est bloquée pendant 30 jours; cette règle ne doit pas être confondue avec le rappel d’une `ContactRequest` liée à une mission.
- La relance est proposée uniquement pour `ContactRequest` en attente; aucun bouton n’est ajouté aux demandes directes.

### Avancement de l’étape 2 — Pourvoyeur

- **Implémenté :** bloc d’accueil « À suivre » avec compteurs distincts; disponibilité et états dans le suivi; candidatures, demandes directes et mises en relation séparées; action **Examiner** sur les candidatures en attente; actualités publiées en second plan.
- **Implémenté :** relance en POST protégé par CSRF; le bouton redevient disponible 48 heures après la dernière relance.

### Avancement de l’étape 3 — Membre-consultant

- **Implémenté :** l’accueil sépare adhésion et roster, expose les dates d’adhésion utiles et précise l’effet d’une expiration sur la visibilité du profil et les ressources réservées.
- **Implémenté :** demandes directes et invitations liées à une mission sont regroupées comme réponses à donner, avec leur destination; l’état vide confirme qu’aucune réponse n’est attendue.
- **Implémenté :** les appels à mission, opportunités non expirées, ressources accessibles et actualités publiées sont regroupés sous les tâches prioritaires.

## Décisions et corrections de l’étape 1

- **Corrigé dans le code :** le compteur Bureau des missions actives filtre `Mission.statut="ACTIVE"`; les adhésions actives sont comptées depuis `Membership` validées et non expirées; « Mises en relation » ne compte plus les simples sollicitations; les KPI pourvoyeur « Missions actives » exclut les brouillons et missions annulées; les listes de candidatures retenues n’utilisent plus le statut inexistant `TERMINEE`.
- **Règles documentées :** pas de délai de réponse inventé; afficher une ancienneté, pas « en retard ». Une relance de sollicitation liée à une mission suit l’intervalle existant de 48 h après la précédente; une demande directe n’a pas de relance. Les destinations actuelles et manquantes sont listées dans le référentiel ci-dessus.
- **Règle d’adhésion appliquée :** `Membership.est_actif` et `Membership.est_membre_actif` renvoient maintenant tous deux vrai uniquement si le statut est `VALIDE` et la date d’expiration est valide; les contrôles d’accès membre et indicateurs concernés s’alignent dessus.
- **Modèle à respecter pour les candidatures :** leurs seuls statuts sont `EN_ATTENTE`, `RETENU`, `REFUSE`; la fin d’une mission est portée séparément par `Mission.statut`.

## Suite P4 — Contrat des statuts avant validation multi-rôle

La clôture d’une mission a révélé qu’une ancienne écriture `MissionApplication.TERMINEE` créait une valeur étrangère aux choix du modèle; elle a été remplacée par la fin de `Mission` et une migration des valeurs historiques. La candidature, l’invitation et la collaboration restent aujourd’hui rapprochées implicitement par mission et consultant. Ces corrections ponctuelles confirment la nécessité de formaliser les graphes de transition et les relations avant la validation finale.

L’étape 6 du [TODO P4](../../TODO.md) fait donc une revue des cycles de vie avant l’étape 7. La convention proposée est de garder les états spécifiques à chaque modèle, avec un contrat commun sur les transitions, les rôles, les effets, l’historique, les migrations et la prochaine destination. La revue inclut aussi l’adhésion et son expiration, le roster et l’éligibilité, les demandes directes, incidents/sanctions, les paiements et la publication.

## Proposition par espace

### 1. Pourvoyeur : « Mes consultants et mes collaborations »

Ordre proposé :

1. **Mes consultants et collaborations** — retrouver les consultants sollicités, l’état de la relation et la dernière activité.
2. **Disponibilité déclarée** — afficher « Recherche active », « Ouvert aux opportunités » ou « Indisponible », selon le profil du consultant; présenter cette information comme sa déclaration, pas comme une garantie qu’il acceptera une mission.
3. **À relancer / en attente** — mettre en évidence les demandes de contact sans réponse et proposer d’ouvrir la demande ou de relancer lorsque l’action est permise. Afficher depuis quand elle attend une réponse, sans inventer de délai promis.
4. **Actions liées aux offres** — publier une mission, consulter les candidatures reçues et transmettre un feedback restent accessibles, mais viennent après le suivi des consultants et des collaborations.
5. **Nouveautés AMEE** — un accès secondaire aux nouveautés utiles de la plateforme, si elles sont destinées aux pourvoyeurs.

Pour chaque consultant suivi, proposer une carte contenant : profil, disponibilité déclarée, demande ou mission associée, état de la collaboration, dernière activité, rôle/service attendu ensuite et action principale. Distinguer candidature à une offre, demande de contact directe et collaboration acceptée; ces parcours ont des états différents.

Les états de mission restent visibles dans la section secondaire : **Brouillon**, **Publiée**, **Candidatures à examiner**, **En attente**, **Collaboration en cours**, **Terminée**, **Annulée**. Certains états UX doivent être déduits des candidatures et demandes de contact; ils ne sont pas tous stockés comme un statut unique.

### 2. Membre-consultant : « Mon parcours et mon activité »

Un seul espace, avec une priorité en haut : s’assurer que l’adhésion est à jour pour conserver l’accès consultant et ne laisser aucune demande de collaboration sans réponse.

- **Mon adhésion et mes accès** — statut à jour, date d’expiration, paiements récents, historique et prochaine étape avant toute perte d’accès. Si l’adhésion est en règle, confirmer qu’aucune action de cotisation n’est attendue.
- **Mes collaborations** — demandes reçues à accepter/refuser, invitations à traiter, missions actives et suivis attendus. Indiquer clairement s’il reste une demande sans réponse et ouvrir directement cette demande.
- **Mon dossier roster** — statut d’évaluation et prochaine étape, distincts de l’adhésion; montrer ce bloc si une action est attendue ou si le dossier n’est pas encore validé.
- **Quoi de neuf sur la plateforme** — nouvelles missions, opportunités, ressources et actualités, dans un bloc secondaire.
- **À faire maintenant** — la tâche prioritaire parmi la cotisation, une demande de collaboration ou un dossier à compléter, avec une destination claire.

La validation consultant ne doit pas cacher l’adhésion, et l’adhésion active ne doit pas faire croire que le roster est automatiquement validé. Les deux statuts doivent rester distincts.

### 3. Bureau : « Décisions et suivis à traiter »

Ordre proposé, tenant compte du besoin de prévenir les litiges, réagir vite et accéder rapidement aux fonctions d’une plateforme récente où l’AMEE communique beaucoup :

1. **À surveiller / agir rapidement** — incidents, signalements, réexamens et situations qui demandent une réponse du Bureau; chaque carte ouvre le dossier et ses actions autorisées.
2. **Communications et activité récente** — nouveaux dossiers, notifications et décisions récentes, avec accès rapide aux fonctions de communication.
3. **Décisions du Bureau** — adhésions à examiner, dossiers roster soumis et décisions en attente.
4. **En attente d’une autre étape** — dossiers qui attendent COMPTA, une pièce ou une réponse du membre, ou un retour du Conseil.
5. **Repères** — volumes membres/consultants et indicateurs de gouvernance, après les actions et alertes.

Chaque élément devrait préciser **le rôle ou le service attendu** : Bureau, COMPTA, membre/consultant, pourvoyeur ou Conseil. Ne pas afficher le nom d’une personne assignée au tableau de bord; ouvrir le dossier pour les informations accessibles selon les droits. Aucun délai garanti n’est suggéré.

## Proposition pour les personnes qui cumulent des rôles

Garder des espaces et des actions clairement séparés. Quand un membre-consultant est aussi actif au Bureau :

- afficher le contexte courant (« Espace membre-consultant » ou « Backoffice Bureau ») dans l’en-tête;
- après connexion, ouvrir le backoffice Bureau par défaut, avec un raccourci vers l’espace membre-consultant;
- rendre le changement de contexte visible par un code couleur et le nom de l’espace dans l’en-tête;
- donner un accueil propre à chaque espace et, si utile, un accès depuis l’un vers l’autre;
- conserver l’action prioritaire propre au contexte courant.

## Tes réponses intégrées

- **Pourvoyeur :** priorité au consultant et à la collaboration — disponibilité déclarée, besoin de relancer et état de la relation. Les offres à publier et suivre restent importantes, mais secondaires dans l’accueil.
- **Membre-consultant :** vérifier que la cotisation est à jour pour maintenir les accès, suivre les demandes de collaboration sans retard, et voir les nouveautés utiles de la plateforme.
- **Cumul membre-consultant et Bureau :** ouvrir le Bureau par défaut pour les obligations du rôle, permettre de passer facilement à l’espace personnel et rendre la transition perceptible par une couleur ou un libellé propre à chaque espace.
- **Bureau :** faciliter la prévention des litiges, la réaction rapide et l’accès aux fonctions de communication, car la plateforme est récente et l’AMEE y communique beaucoup.
- **Dossiers en attente :** ne pas nommer de personne. Indiquer le rôle ou le service attendu lorsque l’application peut l’établir.

## Maquettes textuelles annotées

Ces maquettes décrivent une première hiérarchie. Les actions qui n’existent pas encore dans le code sont signalées comme telles; leurs liens ne sont pas à créer avant validation du parcours correspondant.

### Pourvoyeur d’emploi

| Ordre | Bloc affiché | Règle et état montré | Action et destination |
|---|---|---|---|
| 1 | **À suivre avec mes consultants** — consultant, disponibilité déclarée, collaboration ou demande liée, dernière activité | Afficher les consultants avec lesquels le pourvoyeur a une demande ou une collaboration. La disponibilité est celle déclarée par le consultant et afficher sa date de mise à jour seulement si elle est fiable. | **Ouvrir le profil** ou **Voir la collaboration**; mener au profil ou au détail de la demande/mise en relation. |
| 2 | **Une réponse est attendue** — demandes sans réponse et ancienneté de la demande | Séparer demandes directes, invitations liées à une mission et candidatures. Ne pas traiter une demande récente comme étant déjà en retard; aucun seuil de relance n’est fixé à ce stade. | **Ouvrir la demande**; afficher **Relancer** seulement si les règles actuelles ou validées l’autorisent. |
| 3 | **Mes offres et candidatures** — brouillons, missions publiées, candidatures reçues | Donner un résumé des offres sans le faire dominer le tableau de bord. Montrer distinctement les candidatures et les demandes de contact. | **Créer une mission**, **Examiner les candidatures**, ou **Voir la mission**. |
| 4 | **À découvrir** — actualités, ressources ou nouveautés destinées aux pourvoyeurs | Bloc secondaire, limité aux contenus pertinents; éviter les listes longues sur l’accueil. | **Lire** ou **Voir les nouveautés**. |

### Membre-consultant

| Ordre | Bloc affiché | Règle et état montré | Action et destination |
|---|---|---|---|
| 1 | **Ma prochaine action** — une action prioritaire choisie parmi adhésion, demandes et dossier roster | Si l’adhésion approche de son expiration ou n’est pas à jour, expliquer le statut et l’action; si tout est à jour, indiquer clairement qu’aucune action de cotisation n’est attendue. | **Voir mon adhésion** ou ouvrir directement la demande/dossier à traiter. |
| 2 | **Mon adhésion et mes accès consultant** — statut, date d’expiration, paiements récents | Toujours distinct du statut consultant. L’accès est actif seulement si le statut est `VALIDE` et la date d’expiration n’est pas dépassée. | **Voir l’historique** ou suivre l’action de renouvellement validée par l’AMEE. |
| 3 | **Mes demandes de collaboration** — en attente de réponse du membre, acceptées ou retirées | Mettre en premier les demandes nécessitant une réponse; afficher « Aucune réponse à donner » lorsqu’il n’y en a pas. Ne pas afficher l’identité d’une personne assignée côté AMEE. | **Répondre** ou **Voir mes collaborations**, vers le détail de la demande. |
| 4 | **Mon dossier roster** — brouillon, soumis, validé ou refusé | Montrer si une étape membre est requise ou si le dossier est en cours d’examen. L’adhésion et le roster ont des statuts séparés. | **Continuer mon dossier**, **Voir le suivi** ou **Demander un réexamen**, selon le statut et les actions autorisées. |
| 5 | **Quoi de neuf ?** — missions, opportunités, ressources et annonces récentes | Contenu secondaire et limité aux nouveautés publiées depuis la dernière consultation lorsque cette donnée existe; sinon afficher simplement les dernières publications. | **Découvrir** et mener à la ressource ou liste correspondante. |

### Bureau

| Ordre provisoire | Bloc affiché | Règle et état montré | Action et destination |
|---|---|---|---|
| 1 | **À surveiller** — litiges, incidents, réexamens et signalements qui attendent une action habilitée | Afficher les cas ouverts ou en attente; montrer le nombre et le type de suivi, jamais le nom d’une personne assignée. | **Traiter** et ouvrir le dossier avec ses actions autorisées. |
| 2 | **Communications et activité récente** — annonces, notifications, nouveaux éléments et décisions récentes | Prioriser les événements récents et les accès de communication utilisés par le Bureau; éviter un flux exhaustif. | **Voir les notifications**, **Publier une actualité** ou ouvrir la fonction correspondante. |
| 3 | **Décisions à prendre** — adhésions et dossiers roster soumis | Montrer uniquement les files relevant du Bureau; distinguer les éléments à décider de ceux qui attendent une étape extérieure. | **Examiner les adhésions** ou **Examiner les dossiers roster**. |
| 4 | **En attente d’une étape** — rôle ou service attendu | Employer des libellés comme « En attente de COMPTA », « En attente du membre » ou « En attente du Conseil », sans nommer de personne. N’afficher que les dépendances réellement connues. | Ouvrir le dossier en lecture ou en suivi selon les permissions du Bureau. |
| 5 | **Repères** — volumes de dossiers, membres et consultants; indicateurs financiers selon les règles déjà décidées | Les chiffres financiers restent visibles conformément à ta décision; le bouton **Détails** de Finance reste réservé à COMPTA et SUPERADMIN. | Ouvrir la liste métier pertinente; le détail financier n’est cliquable que pour les rôles habilités. |

### Repère de changement d’espace pour les rôles cumulés

Quand une personne du Bureau ouvre son espace membre-consultant ou l’inverse, conserver un bandeau ou une couleur distincte et le libellé explicite **Backoffice Bureau** / **Espace membre-consultant**. Le bouton de bascule doit indiquer la destination avant le clic. La connexion ouvre le Bureau par défaut pour les personnes concernées; cette règle ne doit pas modifier la destination des autres comptes.

## Ordre Bureau retenu

Ordre approuvé : alertes/litiges et réaction rapide d’abord, communications et accès rapides ensuite, décisions d’adhésion et de roster après. Les maquettes annotées ci-dessus suivent cet ordre.

## Prochaine étape proposée

Avant la validation multi-rôle, réaliser l’étape 6 du [`TODO.md`](../../TODO.md) : arrêter le contrat des statuts et transitions à partir de l’inventaire de [la revue dédiée](convention-etat-transitions-p4.md), décider des liens explicites entre les entités et migrer les valeurs historiques. La validation UX et multi-rôle devient l’étape 7.
