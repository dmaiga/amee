# Inventaire des profils et formulaires — P4, lot 1

**Périmètre :** lecture statique du code pour le compte membre, le dossier d’adhésion et le profil consultant/roster. Cet inventaire décrit le comportement actuel; il ne décide pas de la cible d’architecture et ne change aucune donnée.

Références principales : [`accounts/models.py`](../../accounts/models.py), [`memberships/models.py`](../../memberships/models.py), [`roster/models.py`](../../roster/models.py), [`memberships/forms.py`](../../memberships/forms.py), [`roster/forms.py`](../../roster/forms.py), [`portals/views.py`](../../portals/views.py), templates de profil et de dossier.

## 1. Où vivent les données

Il n’existe pas de modèle `MemberProfile` séparé. Les données personnelles sont stockées sur `User`; le dossier d’adhésion est un `Membership` lié en one-to-one; le dossier expert est un `ConsultantProfile` lié en one-to-one au même utilisateur. Une même personne peut donc porter les trois ensembles de données.

| Enregistrement | Responsabilité actuelle | Création / édition principale |
|---|---|---|
| `User` | Identité, connexion, coordonnées personnelles, rôle et état du compte | Inscription candidat, `MemberEditForm`, administration Django |
| `Membership` | Candidature et pièces d’adhésion, décision d’adhésion, période d’accès membre | `AdhesionDossierForm` à la création; actions Bureau/Trésorerie; administration partiellement en lecture seule |
| `ConsultantProfile` | Profil professionnel, pièces roster, éligibilité, disponibilité, publication et suivi de validation | `ConsultantApplicationForm`, `ConsultantDisponibiliteForm`, commandes métier et administration Bureau |
| `DecisionEligibilite`, `RosterDecisionHistory` | Historique des décisions d’éligibilité et de validation du profil | Services/méthodes métier; consultés dans le détail Bureau |

## 2. Inventaire des champs

### `User` — identité personnelle et compte

Les champs hérités d’`AbstractUser` concernés sont `first_name`, `last_name`, `username`, `password`, `is_active`, `is_staff`, `is_superuser`, `last_login` et `date_joined`. La connexion utilise l’email; `username` est généré si vide.

| Champ personnalisé | Type / contrainte | Usage et écriture observés |
|---|---|---|
| `email` | Email unique | Identifiant de connexion; affiché au membre et utilisé comme adresse de compte. Il n’est pas dans le formulaire de modification personnelle. |
| `phone`, `secondary_phone` | Texte, 30 caractères | Coordonnées personnelles; modifiables par le membre. Le téléphone du compte peut servir de repli aux coordonnées professionnelles du consultant. |
| `nationalite`, `pays_residence` | Texte | Modifiables par le membre. Le pays de résidence est également utilisé comme critère de localisation dans l’annuaire. |
| `photo` | Image sécurisée, privée, limite de côté 800 px | Modifiable par le membre. Visible au pourvoyeur si le consultant a choisi la publication de son identité, après accord de contact, ou selon la règle spécifique des membres actifs du Bureau. |
| `id_membre_association` | Texte unique, facultatif | Identifiant d’adhérent généré par les opérations d’adhésion; affiché au membre et au Bureau; non modifiable dans le formulaire personnel. |
| `organization` | FK facultative vers `Organization` | Rattachement organisationnel; affiché dans quelques vues Bureau, absent du formulaire personnel. |
| `role` | Choix de rôle | Pilotage des espaces et permissions; modifié par les opérations d’activation/validation et l’administration, pas par le membre. |
| `statut_qualite` | Choix (`NORMAL`, `SURVEILLANCE`, `SUSPENDU`, `BANNI`) | État qualité du compte; séparé du statut d’adhésion et du roster. |
| `is_active_account` | Booléen | Blocage de compte distinct de `is_active` Django et de `statut_qualite`. |
| `email_confirme_le`, `donnees_acceptees_le` | Dates/horodatage facultatifs | Confirmation d’email et preuve horodatée du consentement d’inscription; renseignés dans le parcours d’inscription. |
| `external_id` | UUID unique, non éditable | Identifiant technique stable. |

Le profil personnel affiche le nom, l’email, le rôle, l’identifiant membre, la photo, les téléphones, le pays/la nationalité, l’adhésion, quelques paiements et un résumé du roster. Le formulaire `MemberEditForm` ne modifie que prénom, nom, téléphone, téléphone secondaire, photo, nationalité et pays de résidence.

### `Membership` — dossier d’adhésion

| Groupe | Champs | Usage actuel |
|---|---|---|
| Liaison | `user` (one-to-one) | Un dossier d’adhésion au plus par compte. |
| Critères et formation | `eligibilite_option`, `diplome_niveau`, `diplome_intitule`, `annee_diplome` | Saisis dans `AdhesionDossierForm`; repris en préremplissage du formulaire roster si le dossier consultant ne contient pas encore son diplôme principal. |
| Pièces | `cv_document`, `diplome_document` | Fichiers privés; accessibles au propriétaire et aux rôles Bureau habilités. Le CV est redemandé dans le dossier roster à une autre fin. |
| Décision | `statut`, `valide_par`, `motif_refus` | `EN_ATTENTE`, `VALIDE`, `REFUSE`; le candidat transmet le dossier, le Bureau décide, la Trésorerie enregistre l’adhésion/cotisation. |
| Période d’accès | `date_activation`, `date_expiration` | Calcul de l’accès membre avec le statut `VALIDE`; les dates sont écrites par les opérations de paiement/activation. |
| Suivi | `cree_le` | Date de création du dossier. |

Le formulaire d’adhésion est montré au compte `VISITEUR` uniquement en l’absence de `Membership`; il rend obligatoires option d’éligibilité, diplôme, année, CV et pièce de diplôme. Après création, le candidat voit le suivi, tandis que les actions de décision et d’activation sont dans les écrans Bureau/Trésorerie. `MembershipAdmin` interdit ajout/suppression et rend le statut et les dates principaux en lecture seule; d’autres champs de dossier restent éditables par ce modèle d’administration.

### `ConsultantProfile` — profil professionnel et roster

| Groupe | Champs | Format / usage actuel |
|---|---|---|
| État du dossier | `statut`, `valide_par`, `date_validation`, `motif_refus`, `motif_reexamen` | Cycle de validation `BROUILLON`, `SOUMIS`, `VALIDE`, `REFUSE`; rendu au consultant et au Bureau, transitions via services métier dans les vues. |
| Positionnement | `titre_professionnel`, `resume_public`, `niveau_seniorite` | Titre et résumé libres; seniorité à choix. Présentés à l’annuaire client selon les règles de visibilité. |
| Expertise | `mots_cles`, `domaines_autres`, `domaines_expertise`, `secteurs_experience` | `mots_cles` est une liste JSON de codes (10 max); `domaines_autres` est libre; `domaines_expertise` est un texte lisible assemblé depuis ces deux sources dans le formulaire. Les secteurs sont en texte libre. Le Bureau filtre le roster par les codes; les clients voient le texte d’expertise et les secteurs. |
| Expérience et couverture | `annees_experience_ees`, `experience_geographique` | Années entières; zones en texte libre. L’expérience contribue au calcul d’éligibilité; la localisation est filtrée dans l’annuaire. |
| Langues | `langues_niveaux`, `langue_autre_nom`, `langues` | `langues_niveaux` garde les codes/niveaux CECRL; `langues` est la projection lisible générée à l’enregistrement. Référentiel courant : français, anglais, bambara, arabe, portugais, espagnol et une langue libre. |
| Certifications et attestations | `certifications`, `attestations` | Deux champs texte libre séparés; le formulaire suggère une saisie séparée par virgule pour les deux. L’aide d’`attestations` cite aussi des certifications, ce qui fait se recouvrir leur sens. |
| Formation et éligibilité | `diplome_principal_niveau`, `diplome_principal_intitule`, `diplome_principal_environnement`, `annee_diplome_principal`, `autre_diplome_pertinent`, `annee_autre_diplome` | Champs du dossier roster utilisés par `evaluation_eligibilite`; plusieurs reprennent le diplôme déjà fourni à l’adhésion. |
| Décision d’éligibilité | `eligibilite_decision`, `eligibilite_decidee_le`, `eligibilite_decidee_par`, `motif_reexamen_eligibilite` | Décision du Bureau/Conseil et réévaluation; journal complémentaire dans `DecisionEligibilite`. `eligibilite_validee` est calculé depuis la décision. |
| Documents | `cv_document`, `cv_public` | Deux fichiers privés distincts : CV d’évaluation interne et CV partagé après acceptation d’une demande de contact. `cv_public` n’est pas rendu public par la seule case de publication du nom/photo. |
| Liens professionnels | `lien_cv`, `lien_linkedin` | `lien_linkedin` figure dans le formulaire courant et le détail consultant. `lien_cv` est absent du formulaire courant; il apparaît seulement dans un ancien template non relié par les URLs actuelles. |
| Coordonnées de contact | `email_professionnel`, `telephone_professionnel` | Facultatifs; le téléphone est normalisé au format international. Les coordonnées professionnelles ne sont partagées qu’après acceptation d’une mise en contact; en leur absence, l’application utilise le téléphone/email du compte. |
| Disponibilité et accès au roster | `statut_professionnel`, `est_disponible` | Situation professionnelle à choix et visibilité/disponibilité séparées. L’accès effectif au roster exige aussi profil `VALIDE`, adhésion active et absence de blocage qualité. |
| Publication d’identité | `publication_publique`, `publication_acceptee_le` | Choix facultatif et horodaté pour montrer nom, prénom et photo aux pourvoyeurs connectés; révocable. |
| Règlement et suivi | `reglement_accepte_le`, `reglement_version_acceptee`, `profil_modifie_le`, `profil_modifie_par` | Acceptation du règlement et traçabilité des changements après validation; aucune confirmation ou revalidation périodique. |
| Identifiant et recommandation | `id_consultant`, `recommande_amee`, `recommande_le` | Identifiant attribué à la première validation; recommandation décidée par le Bureau. |
| Interne / technique | `notes_interne_bureau`, `cree_le`, `mis_a_jour_le` | Notes de suivi Bureau et horodatages; les notes internes ne sont pas affichées au consultant/annuaire. |

## 3. Formulaires, écrans et règles de validation

| Parcours | Formulaire / écran | Champs et validation observés |
|---|---|---|
| Première demande d’adhésion | `CandidatRegistrationForm` / `auth/register.html` | Prénom, nom, email, téléphone, pays facultatif et consentement requis. Pas de document à cette étape. L’email est normalisé en minuscules; confirmation avant accès au dossier. |
| Dossier d’adhésion | `AdhesionDossierForm` / `candidat/dossier.html` | Option d’éligibilité, niveau/intitulé/année du diplôme, CV et diplôme requis. Le stockage se fait sur `Membership`. |
| Profil personnel | `MemberEditForm` / `membres/profile/edit_profile.html` | Champs `User` décrits ci-dessus; ni email, rôle, identifiant membre ni données d’adhésion ne sont modifiables ici. Les téléphones sont seulement contrôlés par longueur minimale dans le code actuel. |
| Dossier roster | `ConsultantApplicationForm` / `membres/roster/form.html` | CV d’évaluation requis; diplôme principal, année et expérience requis; au moins une langue avec niveau; nom requis pour une langue « autre »; année d’un autre diplôme requise si son intitulé est saisi; maximum 10 codes d’expertise; année limitée à 1950–année courante; expérience plafonnée à 60 ans; téléphone professionnel normalisé. Une nouvelle soumission exige l’acceptation du règlement. |
| Disponibilité | `ConsultantDisponibiliteForm` / `membres/roster/dashboard.html` | Situation actuelle, disponibilité dans le roster et publication du nom/photo. Enregistré séparément sans revalider le dossier. |
| Décision Bureau | `DecisionEligibiliteForm` et commande `roster_eligibilite` / `roster_detail.html` | Le service `decider_eligibilite` contrôle le graphe; motif requis pour soumission au Conseil/refus; date, auteur/référence et motif requis pour une décision du Conseil. Les décisions et l’opérateur sont historisés. |

Dans `ConsultantApplicationForm`, la modification d’un profil déjà validé provoque une resoumission pour les champs du dossier, mots-clés et langues, sauf `email_professionnel` et `telephone_professionnel`. Les changements de diplôme principal/secondaire et d’années d’expérience remettent aussi l’éligibilité à `NON_EVALUEE` avec historique. La disponibilité possède un formulaire séparé qui ne revalide pas. Le statut professionnel figure toutefois dans les deux formulaires : le même changement peut donc avoir un effet différent selon l’écran utilisé. La case de publication et l’acceptation du règlement ne sont pas dans la liste des champs qui déclenchent la revalidation du profil.

**Mise à jour de la règle métier (06/12/2026) :** le constat ci-dessus décrit l’ancien comportement observé pendant l’inventaire. Il est remplacé par la règle validée ensuite : les modifications d’un profil approuvé ne le renvoient plus automatiquement en validation et ne réinitialisent plus son éligibilité. La date, l’auteur et l’historique des modifications sont visibles au Bureau; celui-ci peut suspendre la visibilité et demander une revue complète avec motif.

## 4. Affichage, recherche et permissions observés

- **Membre lui-même :** voit ses coordonnées, son dossier d’adhésion et ses documents, les paiements d’adhésion/cotisation, ainsi qu’un résumé du roster; modifie ses données personnelles séparément du dossier consultant.
- **Bureau :** liste et filtre les dossiers roster par statut et code d’expertise; le détail réunit critères d’éligibilité, pièces, décision et historique. Le dossier d’adhésion et ses justificatifs sont aussi consultés depuis le détail membre.
- **Pourvoyeur :** l’annuaire n’affiche que les profils publiés/actifs au roster. Le nom et la photo sont masqués si le consultant n’a pas opté pour la publication et qu’aucune demande de contact n’a été acceptée. Les coordonnées et le CV restent soumis au contrôle d’accès de contact.
- **Administration Django :** `UserAdmin` expose les comptes aux administrateurs; `MembershipAdmin` interdit ajout/suppression; `ConsultantProfileAdmin` rend le statut du roster en lecture seule et protège l’accès Bureau. Les autres champs du `ConsultantProfile`, dont `eligibilite_decision`, ne sont pas explicitement déclarés en lecture seule dans cet admin.
- **Annuaire client :** le template présente un champ de recherche `q` annoncé comme « Nom, compétence ou mot-clé », mais `ExpertListView.get_queryset()` ne consomme pas `q`. Le filtre localisation fonctionne sur pays du compte et texte géographique; les filtres « déjà collaboré », « nouveaux » et « recommandés » sont reliés. Le filtre domaine est dans la liste Bureau, pas dans l’annuaire client.

## 5. Écarts de structure à arbitrer dans les lots suivants

1. **Profil membre éclaté :** identité dans `User`, critères/pièces dans `Membership`, expertise dans `ConsultantProfile`; aucun objet métier unique ne représente le dossier complet, même si les écrans les rapprochent.
2. **Données de diplôme recouvrantes :** niveau/intitulé/année existent dans `Membership` puis dans le dossier roster; le formulaire roster préremplit certains champs depuis l’adhésion, mais les deux valeurs peuvent ensuite diverger. `eligibilite_option` d’adhésion et décision d’éligibilité du roster décrivent deux étapes voisines et doivent rester clairement différenciées.
3. **Données structurées et projections :** compétences et niveaux de langue ont des sources codées, avec texte lisible stocké en parallèle; secteurs, zones, certifications et attestations restent libres. Les règles de synchronisation reposent surtout sur `ConsultantApplicationForm`, pas sur des contraintes de modèle.
4. **Certifications/attestations :** deux zones texte et saisie par virgule rendent difficiles la vérification, le tri et le filtrage; leur sémantique se recoupe.
5. **Documents répétés :** CV demandé à l’adhésion puis au roster; la différence d’usage est réelle (dossier d’adhésion vs évaluation/partage consultant), mais le parcours peut demander deux dépôts sans expliquer/réutiliser le premier.
6. **Validation téléphone incohérente :** les coordonnées personnelles ont un simple seuil de longueur, sans normalisation internationale; le nettoyage de `phone` tente aussi de lire `secondary_phone` avant que ce dernier soit nettoyé et aucun `clean_secondary_phone` distinct n’existe. Le téléphone professionnel, lui, a une règle internationale dédiée.
7. **Effet dépendant de l’écran :** `statut_professionnel` est dans le formulaire de profil soumis à revalidation et dans le formulaire de disponibilité sans revalidation; clarifier quelle opération il représente.
8. **Décision modifiable hors commande :** l’admin consultant autorise l’édition directe de champs de décision hors de `decider_eligibilite`, ce qui peut éviter le registre/historique métier.
9. **Restes d’interface :** `membres/roster/postuler.html` n’est pas la template de la route actuelle et référence plusieurs champs absents de `ConsultantApplicationForm` (`lien_cv`, `domaines_expertise`, `langues`); `lien_cv` n’est pas présent dans le formulaire courant.
10. **Recherche annoncée mais non branchée :** le champ `q` de l’annuaire client n’a pas de traitement côté queryset.

Ces points sont des constats à examiner dans le lot d’architecture et la proposition. Aucune suppression de champ, migration ou changement de règle métier n’est inclus dans le lot 1.
