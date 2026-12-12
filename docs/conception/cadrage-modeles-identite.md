# Cadrage des modèles d'identité (lot 23)

**État : étude validée le 2026-12-12 ; partie visibilité et consentements livrée (lot 22).** Les anciens champs de consentement sont retirés ; reste le nettoyage optionnel (`secondary_phone`, `username`, `is_staff`). Prépare la partie identité du lot 22. Décisions de fond dans [identite-visibilite-acces.md](identite-visibilite-acces.md). Aucune migration n'est faite par cette étude.

## 1. Inventaire (état du code au 2026-12-12)

Trois modèles portent la personne : `accounts.User` (compte), `memberships.Membership` (adhésion, une par personne), `roster.ConsultantProfile` (profil consultant, une par personne).

### User : compte et identité de base
| Champs | Rôle réel | Remarque |
|---|---|---|
| email, password, is_active, is_active_account, email_confirme_le, last_login, date_joined | Compte | Rien à changer. |
| role | Identité (membre, consultant, pourvoyeur, visiteur) et, par héritage, SUPERADMIN, BUREAU, COMPTA | L'accès de gestion est déjà porté par `AccesGestion` (lot 21). Les trois rôles de gestion restent dans `role` pour les comptes existants. |
| first_name, last_name, photo, photo_miniature | Identité de base | Bonne place. |
| phone, secondary_phone, nationalite, pays_residence | Coordonnées et situation de la personne | Privés, partagés seulement après mise en relation. |
| id_membre_association | Numéro de membre | 17 fichiers l'utilisent. |
| statut_qualite | Sanction (normal, surveillance, suspendu, banni) | Interne. |
| donnees_acceptees_le | Consentement à l'inscription | Un des trois consentements (voir 3.5). |
| organization | Organisation de la personne | Affiché au Bureau (retours, roster). |
| username, is_staff, is_superuser, groups, user_permissions, external_id | Technique Django | `username` est généré, plus utile qu'en repli d'affichage. |

### Membership : adhésion et dossier d'éligibilité
statut, date_activation, date_expiration, valide_par, motif_refus, cree_le (adhésion) ; eligibilite_option, diplome_niveau, diplome_intitule, annee_diplome, diplome_document, cv_document (dossier d'éligibilité déclaré à l'inscription).

### ConsultantProfile : profil consultant et évaluation
- **Profil montré** : titre_professionnel, resume_public, niveau_seniorite, annees_experience_ees, secteurs, zones, langues, domaines, mots_cles, certifications, attestations, statut_professionnel, est_disponible, recommande_amee, id_consultant.
- **Coordonnées partageables** : email_professionnel, telephone_professionnel, lien_linkedin, lien_cv, cv_public.
- **Dossier d'évaluation (interne)** : cv_document, diplome_principal_*, autre_diplome_*, eligibilite_decision (+ décidée le, par), valide_par, date_validation, motif_refus, motif_reexamen*, notes_interne_bureau.
- **Consentements** : reglement_accepte_le, reglement_version_acceptee, publication_acceptee_le.
- **Visibilité** : publication_publique.

## 2. Doublons et ambiguïtés trouvés

1. **Diplôme saisi deux fois** : `Membership.diplome_*` (inscription) et `ConsultantProfile.diplome_principal_*` (candidature au roster). Le formulaire du roster pré-remplit une partie depuis l'adhésion, puis les deux évoluent séparément.
2. **Trois CV** : `Membership.cv_document` (dossier d'adhésion, privé), `ConsultantProfile.cv_document` (évaluation, interne), `cv_public` (partageable après mise en relation), plus `lien_cv`. Deux CV privés peuvent diverger.
3. **Deux jeux de coordonnées** : `User.phone` et `secondary_phone` (compte) contre `ConsultantProfile.telephone_professionnel` et `email_professionnel` (partage). Ce n'est pas un doublon à fusionner : les premières sont privées, les secondes partageables. Seul le nom prête à confusion. `secondary_phone` n'est lu que par le profil et par la page publique de la trésorerie.
4. **Éligibilité à trois endroits** : `Membership.eligibilite_option` (choix du candidat), `ConsultantProfile.eligibilite_decision` (décision du Bureau), table `DecisionEligibilite` (historique). Les trois ont un sens distinct, mais rien ne l'indique dans le code.
5. **Trois consentements horodatés sans lien** : `User.donnees_acceptees_le`, `ConsultantProfile.reglement_accepte_le` (avec version), `ConsultantProfile.publication_acceptee_le`.
6. **Deux identifiants** : `id_membre_association` (membre) et `id_consultant` (pseudonyme montré aux pourvoyeurs tant que l'identité n'est pas dévoilée).
7. **Validation en double** : `valide_par`, `motif_refus` existent sur `Membership` et sur `ConsultantProfile`. Deux validations différentes (adhésion, roster) : légitime.
8. **`publication_publique` ne veut pas dire ce que le lot 22 lui fait dire.** Aujourd'hui il signifie « montrer nom, prénom et photo aux pourvoyeurs » : un consultant non publié reste **listé**, sous un pseudonyme (« Expert certifié AMEE »). Dans la conception, « privé » veut dire **absent de l'annuaire**. Le remplacer demande donc de trancher le point 4.1 ci-dessous.
9. **Défaut trouvé** : cinq gabarits du pourvoyeur lisent `membership.photo`, un champ qui n'existe pas (la photo est sur `User`). Les photos des candidats ne s'y affichent donc jamais.

## 3. Répartition cible proposée

Principe : un modèle par sujet, la visibilité réglée par la personne et non champ par champ.

1. **User = qui est la personne** : compte, identité de base (nom, prénom, photo, nationalité, pays), coordonnées privées, numéro de membre, sanction, **et la visibilité** : `profil_prive` (booléen) et `consentement_reseau_le`. La visibilité est une propriété de la personne, pas du profil consultant, car elle concerne aussi les membres non consultants dans le réseau.
2. **Membership = l'adhésion** : statut, dates, validation, et le dossier d'éligibilité tel que déclaré à l'inscription. Il reste un **instantané daté** : on ne le réécrit pas quand le profil change.
3. **ConsultantProfile = ce que la personne montre comme consultant** (profil, expertises, coordonnées partageables) **et le dossier d'évaluation interne**. `publication_publique` disparaît (lot 22).
4. **Consentements** : une petite table `Consentement(user, type, version, accepte_le)` remplace les trois champs épars et garde l'historique. Types : données, règle du réseau, règlement du roster.
5. **Pas de fusion des diplômes ni des CV maintenant.** Ce sont des justificatifs d'étapes différentes (adhésion, évaluation). On supprime seulement la double saisie côté candidat (pré-remplissage déjà en place) et on documente le rôle de chaque pièce.

### Champs et niveaux de visibilité
| Niveau (voir la conception) | Champs |
|---|---|
| Identité de base (membres connectés, sauf profil privé) | prénom, nom, photo, titre professionnel |
| Profil consultant (pourvoyeurs connectés, si visible) | résumé, secteurs, zones, langues, expertises, ancienneté, disponibilité |
| Coordonnées (après mise en relation acceptée) | email et téléphone professionnels, LinkedIn, CV public, lien CV |
| Dossier (la personne et la gestion) | diplômes et justificatifs, CV d'évaluation, décisions, notes internes, sanctions, validations |

## 4. Migration proposée (par étapes, sans perte)
1. **Lot 22, partie données** : ajouter `profil_prive` (faux pour tous : comptes existants visibles) et `consentement_reseau_le` (vide, pas de nouveau consentement), puis la table `Consentement` recopiée depuis les trois champs. Les anciens champs sont supprimés dans une étape ultérieure, après vérification.
2. **Correctifs sans risque** (peuvent être faits tout de suite) : remplacer `membership.photo` par `user.photo` dans les cinq gabarits ; afficher le nom complet au lieu de `username` dans les trois gabarits du CMS.
3. **Nettoyage optionnel, lot à part** : renommer ou documenter `secondary_phone`, `username`, `is_staff` ; ajouter en tête de chaque modèle un commentaire sur son rôle.

## 5. Points à trancher avant de coder
1. **Un consultant visible est-il nommé aux pourvoyeurs ?** Aujourd'hui : non tant qu'il n'a pas coché « publier » ou accepté une mise en relation (pseudonyme). Dans la conception : visible = nom et photo montrés. Recommandation : oui, c'est la règle du réseau annoncée à l'inscription. Conséquence : `id_consultant` ne sert plus à masquer, on le garde comme référence interne.
2. **Les consultants qui n'ont jamais publié** deviennent visibles et nommés (décision « comptes existants : visibles par défaut »). Confirmer, car ce n'est pas leur choix actuel.
3. **Table `Consentement`** (recommandé) ou champs sur `User` (plus simple, sans historique) ?
4. **`organization`** : conservée telle quelle ? (usage limité au Bureau).
5. Faire les correctifs de l'étape 2 maintenant, avant le lot 22 ?
