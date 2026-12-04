# Audit - Cahier des charges Roster vs code

Date: 2026-11-01
Source: `docs/input/Roaster AMEE_VP001.docx` (cahier des charges initial, mai 2025, "Roster de Consultants").
Code: branche `main` apres retrait de l'API.

Le cahier des charges (CDC) a evolue au fil des discussions. Cet audit compare le document tel qu'il est ecrit au code actuel. Un ecart n'est donc pas forcement une erreur: il peut etre une evolution decidee depuis. A confirmer au cas par cas avec le Bureau.

> Mise a jour du 2026-12-04 : les mentions du RGPD ci-dessous reprennent le vocabulaire de l'audit initial. Le responsable du projet retient le cadre malien de protection des donnees et l'APDP pour la suite. Le suivi courant figure dans [suivi-ecarts-restants.md](suivi-ecarts-restants.md).

Legende: OK = conforme, PARTIEL = implemente en partie, ABSENT = non implemente, DIVERGE = implemente autrement, BUG = defaut constate dans le code.

## 1. Acces et diffusion controlee

| CDC | Etat | Constat |
|---|---|---|
| Acces gratuit pour institutions, ONG, entreprises. | DIVERGE | Les clients s'inscrivent via un formulaire et sont valides (automatiquement si l'email n'est pas gmail/yahoo/hotmail/outlook, sinon manuellement). L'acces n'est pas libre. Coherent avec "diffusion controlee". |
| Profils visibles uniquement par le public cible sur la plateforme AMEE. | OK | La liste et le detail des experts sont dans l'espace client (`ExpertListView`, `ClientExpertDetailView`). Le site public n'affiche que des compteurs de consultants. |
| Impossible d'editer ou d'imprimer les informations. | ABSENT | Aucune protection a l'impression ni a la copie (pas de CSS d'impression, pas de blocage). A noter: une protection cote navigateur est contournable, seule la limitation des donnees exposees est fiable. |
| Protection des donnees (RGPD). | PARTIEL | Un champ `consentement_publication` existe mais vaut `True` par defaut: le consentement explicite exige par le CDC n'est pas demande. |

## 2. Evaluation et controle qualite

| CDC | Etat | Constat |
|---|---|---|
| Les clients evaluent les consultants apres mission. | OK | `Feedback`: note, commentaire, signalement d'incident. Autorise seulement apres `MISSION_TERMINEE` pour une mission ciblee. |
| Feedback anonyme. | PARTIEL | Le feedback est rattache au client. Il n'est visible ni du consultant ni du public (aucune page consultant ne l'affiche), donc l'anonymat vis-a-vis du consultant tient, faute de page. Le Bureau voit le client. |
| Source de controle: DNACPN (observations, rapports rejetes). | ABSENT | Aucune trace de donnees DNACPN dans le modele. |
| Commission (ecrite "Badri" dans le CDC). | PARTIEL | Un enqueteur est affecte a chaque incident (`IncidentReview.enqueteur`), mais pas de notion de commission. |
| Verification systematique par investigation en cas de mauvaise note. | DIVERGE | L'incident n'est cree que si le client coche `incident_signale`. Une mauvaise note seule ne declenche aucune enquete. |

## 3. Classement des prestations

| CDC | Etat | Constat |
|---|---|---|
| Consultants performants mis en avant dans les suggestions automatiques. | PARTIEL | La liste est triee par `deja_collabore` puis `date_validation`. La note n'intervient pas. Le badge "recommande" est affiche mais n'influence pas l'ordre. |
| Certification "Recommande par l'AMEE" apres 5 evaluations positives. | PARTIEL | `User.est_recommande_amee`: au moins 5 feedbacks avec note >= 4 (seuil non precise dans le CDC). Ne compte que les feedbacks de missions ciblees (`contact_request__consultant`), pas ceux des missions publiques (`application`). |
| 1er signalement: discussion et mediation. | PARTIEL | Niveau 1 = statut `SURVEILLANCE`. Aucune etape de mediation ni de suivi. Un consultant en surveillance reste visible et contactable. |
| 2e signalement: avertissement formel et suspension de 1 a 3 mois. | PARTIEL | Niveau 2 = `SUSPENDU`, sans duree ni date de fin. Aucun mecanisme ne leve la suspension: `est_disponible` est remis a `False` et rien ne le remet a `True`. |
| 3e signalement sous 12 mois: examen par le conseil, bannissement possible. | PARTIEL | `Signalement.niveau` est choisi a la main par l'enqueteur. Pas de comptage automatique, pas de fenetre de 12 mois, pas de passage automatique au niveau suivant. Le niveau 3 n'applique aucun effet (ni examen, ni bannissement). |

## 4. Amelioration continue

| CDC | Etat | Constat |
|---|---|---|
| Resume anonymise des feedbacks pour le consultant, a partir de 10 consultations. | ABSENT | Aucune vue consultant sur les feedbacks, aucun seuil de 10. |
| Ressources de formation en cas de mediation (webinaires, mentorat). | ABSENT | Rien de relie a la mediation. Le CMS publie des ressources, sans lien avec les sanctions. |

## 5. Conditions d'eligibilite

| CDC | Etat | Constat |
|---|---|---|
| Adhesion et cotisations a jour. | OK | `portal_access_required("member")` refuse l'acces aux membres sans adhesion active. `est_actif_roster` exige aussi une adhesion active. |
| Option 1: licence ou plus en environnement + 2 ans d'experience. | ABSENT | Aucun champ diplome, annee de diplome, ni calcul d'eligibilite. Le champ `eligibilite_validee` est un simple booleen. |
| Option 2: 5 ans d'experience avec un autre diplome, soumis au conseil. | ABSENT | Idem. Seul `annees_experience_ees` est collecte, sans controle de seuil. |
| Le conseil valide ou rejette apres verification (CV, references). | PARTIEL | Le Bureau valide ou refuse avec motif (`valider` / `refuser`), historique conserve (`RosterDecisionHistory`). Aucune notion de references ni de verification tracee. |

## 6. Processus d'enrolement

| CDC | Etat | Constat |
|---|---|---|
| Candidature en ligne avec CV, diplomes, attestations. | PARTIEL | Formulaire en ligne avec CV obligatoire (`cv_document`) et attestations en texte. Pas de pieces diplome ni d'attestation d'experience en fichier. |
| Verification Secretariat (membre ? cotisations a jour ?). | PARTIEL | Le controle est automatique (decorateur). Il n'y a pas d'etape Secretariat dans le code, et le role `SECRETARIAT` n'existe pas dans `ROLE_CHOICES`. |
| Verification par le Conseil (pieces, experience, appel ancien employeur). | PARTIEL | Une seule etape de decision, sans checklist. |
| Decision: Eligible Option 1 / Eligible Option 2 / Soumis Conseil / Non eligible. | DIVERGE | Statuts: `BROUILLON`, `SOUMIS`, `VALIDE`, `REFUSE`. Pas de distinction d'option ni de statut "complement demande". Un statut de reexamen (`demander_reexamen`) existe en plus, absent du CDC. |
| Notification de la decision. | OK | Une `Notification` est creee a la validation et au refus. |
| Mise a jour des informations par le membre, avec rappels periodiques. | PARTIEL | Le membre peut modifier son profil. Aucun rappel periodique. Point sensible: toute modification enregistree remet le statut a `SOUMIS` (`ConsultantApplicationForm.save`), donc un consultant valide qui met a jour sa disponibilite perd sa validation. |
| Engagement: signer un document pour accepter le reglement. | ABSENT | Aucune signature ni acceptation du reglement dans le parcours. |

## 7. Structure d'inscription (colonnes)

| Colonne CDC | Etat | Code |
|---|---|---|
| ID_Consultant (1001, 1002...) | DIVERGE | Cle primaire Django, pas de numerotation dediee. |
| ID_Membre_Association (MEM-2024-056) | OK | `User.id_membre_association`, format `MEM-AAAA-NNN`. |
| Nom_Complet | OK | Champs nom / prenom de `User`. |
| Nationalite, Pays_Residence | OK | `User.nationalite`, `User.pays_residence` (texte libre). |
| Email_Professionnel, Telephone_Professionnel | PARTIEL | Email de connexion et `User.phone`. Pas d'email professionnel distinct ni de verification du format avec indicatif pays. |
| Langues_Travail (niveau CECRL) | PARTIEL | `langues`, texte libre, sans niveau structure. |
| Diplome_Principal_Domaine, Annee_Diplome_Principal | ABSENT | Voir section 5. |
| Autre_Diplome_Pertinent, Annee_Autre_Diplome | ABSENT | Voir section 5. |
| Annees_Experience_EES | OK | `annees_experience_ees`. |
| Attestations | OK | `attestations` (texte). |
| Statut_Emploi_Actuel (3 options) | OK | `statut_professionnel`: `RECHERCHE`, `OUVERT`, `INDISPONIBLE`. |
| Domaines_Expertise_Principaux (mots-cles standardises) | DIVERGE | `domaines_expertise` en texte libre, pas de liste standardisee. |
| Secteurs_Experience | OK | `secteurs_experience` (texte). |
| Experience_Geographique | OK | `experience_geographique` (texte). |
| Lien_CV_Actualise | OK | `lien_cv` et fichiers `cv_public` / `cv_document`. |
| Lien_Profil_LinkedIn | OK | `lien_linkedin`. |
| Resume_Profil_Court | OK | `resume_public`. |
| Consentement_Partage_Infos | PARTIEL | `consentement_publication`, mais vrai par defaut (voir section 1). |

Ajouts du code absents du CDC: `titre_professionnel`, `niveau_seniorite`, `certifications`, `est_disponible`, `notes_interne_bureau`, `motif_refus`, `motif_reexamen`, historique des decisions, missions publiques avec candidatures, notifications.

## 8. Defauts constates en lisant le code

- **BUG - filtre de localisation des experts**: `portals/views.py:665` filtre sur `public_profile__localisation`. Ce champ n'existe plus (le profil public a ete separe puis retire). Verifie: la requete leve `FieldError`. Tout client qui utilise le filtre "localisation" obtient une erreur serveur.
- **BUG - statut d'adhesion toujours inactif**: `portals/views.py:1320` lit `request.user.adhesion`, alors que la relation s'appelle `membership` (verifie: `User` n'a pas d'attribut `adhesion`). La page "Mon adhesion" affiche donc toujours "INACTIF", meme pour un membre a jour.
- **Tests du roster obsoletes**: l'ancien `roster/tests.py` importait `ConsultantPublicProfile`, qui n'existe plus (ces tests ont ete supprimes avec les tests d'API). Le roster n'a plus aucun test.
- **Site public**: la FAQ affiche des regles de sanction et de "Recommande" qui ne correspondent que partiellement au code (voir sections 3).

> Mise a jour 2026-11-02: les lignes « Option 1 », « Option 2 », « Diplome principal / autre diplome » et « Decision a 4 issues » sont traitees (voir `registre-risques.md`, suivi phase 4 eligibilite).

## 9. Synthese

| Etat | Nombre de lignes |
|---|---|
| OK | 16 |
| PARTIEL | 17 |
| DIVERGE | 6 |
| ABSENT | 10 |

Ecarts les plus lourds, par ordre de priorite:
1. **Eligibilite non verifiee** (diplomes, options 1 et 2): le coeur du CDC n'est pas modelise. Decision a prendre avec le Bureau: collecter les diplomes (champs + pieces) ou assumer une verification manuelle.
2. **Sanctions incompletes**: pas de duree de suspension, pas de levee, pas de decompte sur 12 mois, niveau 3 sans effet.
3. **Resume anonymise des feedbacks** et seuil de 10 consultations: absents.
4. **Consentement RGPD** pre-coche, et pas d'acceptation du reglement.
5. **Deux bugs** (filtre localisation, statut d'adhesion) a corriger independamment du CDC.
6. **Edition d'un profil valide** qui annule la validation.

## 10. Questions a poser au Bureau

- Le CDC date de mai 2025: quelles regles ont ete modifiees depuis (diplomes, seuils, duree de suspension)?
- DNACPN et "Commission Badri": sont-elles toujours dans le perimetre? Si oui, quelles donnees doivent entrer dans la plateforme?
- La verification du Secretariat doit-elle exister comme etape distincte, avec un role `SECRETARIAT`?
- L'impression et l'edition des profils doivent-elles etre bloquees, et par quel moyen acceptable?
