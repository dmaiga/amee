# Architecture cible et parcours — P4, lot 4

## 1. Décisions d’architecture proposées

Cette proposition réunit les constats des lots 1–2 et la cible de données répétables du lot 3. Elle décrit la cible et sa reprise; elle ne modifie aucun modèle ou dossier. Les noms de modèles sont fonctionnels et pourront être harmonisés avec les conventions Django du projet à l’étape 5.

### Sources de vérité

| Concept | Source de vérité proposée | Ce qui ne doit pas devenir une seconde source |
|---|---|---|
| Identité et connexion | `User` (nom, email de compte, téléphone personnel, rôle/permissions) | Copie d’identité éditable dans un profil de membre ou consultant. |
| Candidature d’adhésion | Un dossier d’adhésion par utilisateur, conservant les éléments et la décision de candidature | Un statut d’adhésion inféré d’un paiement. Payer les frais ne vaut pas acceptation. |
| Droit d’adhésion dans le temps | Enregistrements de période d’adhésion (`MembershipPeriod`) émis par une opération métier validée | Dates d’expiration écrasées comme seul historique; sommes de transactions utilisées pour déduire l’accès. |
| Registre comptable | Opérations et lignes de transaction; les suppressions conservent un instantané dans l’application `audit` | Le comptable peut supprimer une saisie erronée; les événements restent consultables dans l’audit. |
| Paiement groupé | `PaymentOperation`, qui regroupe une action de caisse et ses écritures liées | Paires de lignes adhésion/cotisation sans lien, ou token de session comme seule idempotence. |
| Profil consultant | Agrégat `ConsultantProfile` et ses enregistrements répétables liés | Texte assemblé servant de valeur maître pour filtres ou décisions. |
| Compétences et critères de recherche | Référentiels métier à codes stables, relations normalisées et compléments explicitement libres | Libellés saisis librement interprétés comme une taxonomie. |
| Historique de décision | Historique métier dédié, avec acteur, date, motif et objet de décision | Valeurs courantes seules ou modifications directes d’admin sans trace. |

```mermaid
erDiagram
    USER ||--o| MEMBERSHIP_APPLICATION : depose
    MEMBERSHIP_APPLICATION ||--o{ MEMBERSHIP_PERIOD : ouvre
    USER ||--o| CONSULTANT_PROFILE : possede
    CONSULTANT_PROFILE ||--o{ CONSULTANT_EXPERTISE : declare
    EXPERTISE ||--o{ CONSULTANT_EXPERTISE : classe
    CONSULTANT_PROFILE ||--o{ CONSULTANT_CERTIFICATION : declare
    CONSULTANT_PROFILE ||--o{ CONSULTANT_EXPERIENCE : documente
    CONSULTANT_PROFILE ||--o{ CONSULTANT_LANGUAGE : parle
    LANGUAGE ||--o{ CONSULTANT_LANGUAGE : reference
    PAYMENT_OPERATION ||--|{ TRANSACTION : regroupe
    TRANSACTION ||--o| MEMBERSHIP_PERIOD : finance
    TRANSACTION ||--o{ TRANSACTION : contre_ecriture
```

Les relations du diagramme illustrent la cible. Le dossier d’adhésion conserve les pièces/critères de candidature; une période d’adhésion conserve les dates et la provenance du droit d’accès; le registre conserve les montants. Le service métier crée les objets liés de façon atomique et idempotente.

## 2. Modèles et règles cibles

### Profil et données structurées

| Entité | Données / contraintes principales | Effet d’un changement |
|---|---|---|
| `ConsultantProfile` | Positionnement, résumé, consentement et publication globale, état du profil, date/auteur de la dernière modification après validation. | Le dossier est validé une fois à la soumission initiale. Les changements ultérieurs sont historisés et ne déclenchent pas automatiquement de revalidation. |
| `Expertise` | Référentiel : code unique et immuable, définition, parent facultatif, synonymes, version, actif/déprécié, ordre. | La dépréciation préserve l’historique et désigne un successeur éventuel; aucune suppression en cascade. |
| `ConsultantExpertise` | Unique par profil + expertise; niveau déclaré avec échelle publiée; années dédiées facultatives; complément libre et provenance. | Le consultant peut modifier la déclaration; l’historique indique le changement sans bloquer le profil. |
| `SecteurActivite` / lien profil ou expérience | Référentiel hiérarchique limité et stable; rattachement à l’expérience privilégié, rattachement direct au profil possible pour les expertises sans mission documentée. | Même traitement de revue et de dépréciation que les expertises. |
| `Langue` / `ConsultantLanguage` | Code stable, nom et variantes; une ligne par langue/profil, niveau CECRL et provenance. | Une langue hors référentiel peut être proposée; les modifications restent historisées. |
| `ConsultantCertification` | Intitulé, émetteur, domaine, dates d’obtention/expiration, référence facultative et pièce privée facultative. | Expiration calculable à partir de la date; le consultant peut corriger son historique sans revue unitaire. |
| `ConsultantExperience` | Rôle, période, résumé partageable, secteur(s), expertise(s), pays/zones; identité du client/employeur et preuve facultatives et privées par défaut. | Incohérence de dates refusée; les modifications sont visibles dans l’historique du profil. |
| `Pays` / `ZoneGeographique` | Code stable ISO si applicable, libellé, niveau (pays/région), parent et alias. Une valeur libre demeure un complément non filtrant. | Codes dépréciés restent interprétables dans l’historique et ont une correspondance explicite pour les nouveaux filtres. |
| `CatalogProposal` (flux éditorial léger) | Terme proposé, catégorie, motif/exemple, auteur et statut de revue; la proposition ne peut pas être sélectionnée dans un filtre avant publication du code de référence. | Le gestionnaire de référentiel fusionne, refuse ou publie une entrée; décision et auteur conservés. |

**Validation des données répétables :** une ligne = un élément; unicité sur les couples profil/référentiel quand il n’y a pas plusieurs expériences du même élément; dates cohérentes; listes limitées et tri stable; limites de longueur explicites; clés étrangères vers référentiels protégées (`PROTECT` ou dépréciation plutôt que suppression). Les champs de pièces ont contrôle de type/taille et accès privé. Ces contrôles de saisie ne créent pas une validation métier par ligne.

### Adhésion, périodes et paiements

| Entité | Responsabilité proposée | Contraintes principales |
|---|---|---|
| `MembershipApplication` (évolution du dossier actuel) | Dossier de candidature, choix/critères d’éligibilité, justificatifs, statut de décision, décideur, motif, date et événements de réexamen. Une candidature courante par personne; conserver l’historique des décisions. | État de candidature distinct du paiement et de l’accès. Décision via services seulement, avec auteur/motif/date adaptés. |
| `MembershipPeriod` | Période de droit membre : début, fin, état/correction, et transaction de cotisation source. Historise les renouvellements au lieu d’écraser les périodes précédentes. | Une période ne peut finir avant son début; une transaction ne finance pas deux fois une période; pas de chevauchement actif sauf règle validée. Accès dérivé de la période courante valide et non expirée. |
| `PaymentOperation` | Action de caisse regroupant une opération simple ou une opération composée (ex. frais d’adhésion + cotisation), payeur, acteur, date de réception, moyen de paiement/référence externe éventuels, description, statut et clé d’idempotence. | Clé d’idempotence unique dans son périmètre; mêmes paramètres rejoués renvoient l’opération existante, des paramètres différents avec la même clé sont rejetés. |
| `Transaction` | Ligne d’opération de caisse (entrée ou sortie), montant positif, catégorie, date, payeur/bénéficiaire, auteur, statut et opération idempotente. | Si une ligne est erronée, le comptable la supprime; l’audit conserve le snapshot, l’auteur, la date et le motif facultatif. |
| `AuditEvent` | Trace append-only découplée de l’objet métier, avec action, snapshot, auteur, date et motif. | Les traces de création, validation, suppression et clôture restent consultables même après suppression de la transaction. |
| `MembershipNumber` (ou attribut unique existant conservé) | Identifiant stable et unique, attribué par un service à la première activation prévue par la règle d’adhésion retenue. | Génération atomique et unique en base; réexécution idempotente; aucune réattribution lors d’un renouvellement. |

Le paiement validé alimente le registre. Le service d’application (même clé d’idempotence, verrou transactionnel et contrainte unique) crée ou renouvelle au plus une période d’adhésion par ligne de cotisation admissible. Si la ligne de cotisation est supprimée, la période qu’elle a créée est clôturée et son accès cesse; le comptable peut saisir une nouvelle cotisation. Le suivi des suppressions et des états précédents se fait dans `audit`, sans contre-écriture. Toute règle future de remboursement ou de période de grâce devra rester une décision métier distincte.

Les catégories `ADHESION`, `COTISATION`, catégories organisationnelles, revenus et dépenses sont centralisées dans un référentiel de choix cohérent. Une catégorie précise sa direction et les effets permis; une organisation et une personne ne suivent pas le même droit d’accès. Toute opération composée garde un lien commun et chaque ligne conserve son montant propre.

## 3. Parcours et prochaine action par état

### Membre et adhésion

| État | Écran / information utile | Prochaine action explicite |
|---|---|---|
| Compte créé, email à confirmer | Confirmation et accès à la vérification de l’email | Confirmer l’adresse; aucun dossier d’adhésion ni paiement supposé. |
| Email confirmé, dossier absent/incomplet | Espace candidat avec liste courte des pièces/champs manquants et sauvegarde explicite du brouillon | Compléter puis soumettre le dossier. |
| Dossier soumis/en examen | Accusé de réception, statut et éventuelle demande de complément | Attendre ou fournir le complément demandé; ne pas redemander les données déjà présentes. |
| Dossier refusé | Motif, date/décision et règle de réouverture | Corriger puis déposer une nouvelle version si la procédure le permet. |
| Dossier accepté, frais à régler | Montant et statut séparés de la décision; instructions de paiement et confirmation de réception | Régler les frais; un paiement ne change pas rétroactivement la décision d’acceptation. |
| Droit membre actif | Date de début/fin, historique des périodes, prochains frais éventuels et reçu/transactions | Consulter les justificatifs ou renouveler à l’approche de l’expiration. |
| Expiré / paiement à rapprocher | Dernière période, dernière transaction trouvée, état de rapprochement visible au Bureau | Renouveler ou demander correction; pas de statut actif déduit d’une ligne isolée non rapprochée. |

Le consultant est un rôle/profil rattaché au même compte, pas une seconde identité. L’espace membre présente son état d’adhésion et son accès consultant en contexte, sans recopier nom/contact ou demander une seconde connexion.

### Consultant, profil et correspondance client

| État | Écran / information utile | Prochaine action explicite |
|---|---|---|
| Non inscrit au roster | Explication du service, conditions et bénéfices, champs déjà disponibles préremplis | Démarrer le profil consultant. |
| Brouillon incomplet | Progression par groupes : expertise, expérience, langues, certifications, couverture; erreurs au champ concerné | Compléter les obligatoires et enregistrer. |
| Éligibilité à décider | Critères applicables, pièces et origine des valeurs visibles au consultant/Bureau selon permission | Soumettre; Bureau ou Conseil décide par service avec motif et historique. |
| Éligibilité en revue / soumise au Conseil | Prochaine autorité et élément attendu, sans ambiguïté entre attente Bureau et Conseil | Fournir une pièce ou attendre la décision indiquée. |
| Éligibilité refusée | Critère non satisfait et motif; chemin de réexamen permis | Corriger si accepté par le processus puis demander réexamen. |
| Profil soumis | Résumé du dossier complet soumis ou remis en vérification par le Bureau, motif et étape attendue | Attendre le Bureau ou corriger le dossier. |
| Profil validé mais non trouvable | Raison précise : adhésion inactive, publication non activée, indisponibilité ou blocage qualité | Résoudre la condition indiquée ou activer la publication. |
| Profil publié et actif | Aperçu exact de ce que le client verra, preuve par niveau et dernière mise à jour | Maintenir à jour; gérer la publication et les disponibilités. |
| Modification d’une donnée structurée après validation | Confirmation d’enregistrement et date visible au Bureau; statut/visibilité inchangés | Continuer à utiliser le profil; le Bureau peut demander une revue complète s’il y a un problème. |

Le client filtre les consultants par codes d’expertise, secteurs, langue/niveau, localisation et critères d’expérience. Les résultats expliquent les correspondances visibles. Les filtres ne révèlent pas identité, employeur, pièce ou contact restreint; le consentement et le flux de mise en relation actuels restent applicables.

## 4. Autorisations et responsabilité de décision

- **Consultant :** gérer ses données personnelles, ses déclarations, leur visibilité autorisée et ses pièces; il ne peut pas modifier une décision d’éligibilité ou une période membre.
- **Bureau :** valider le dossier complet à la soumission initiale; consulter les modifications postérieures et, si nécessaire, suspendre la visibilité et demander une nouvelle vérification complète avec motif. Tous les membres habilités à l’espace Bureau peuvent réaliser ces actions.
- **Conseil :** intervenir sur les décisions d’éligibilité qui relèvent de son mandat.
- **Comptabilité/Trésorerie :** créer et valider opérations et écritures selon droits; les consultations financières restent limitées aux profils autorisés. Une validation est historisée et irréversible par édition directe.
- **Bureau :** gérer les référentiels et les propositions de termes via l’accès Bureau; aucun groupe spécialisé supplémentaire n’est créé à cette étape.
- **Pourvoyeur :** voir seulement les attributs et pièces admis par publication, consentement et contact; ni champs internes ni état brouillon.
- **Superadmin :** administration technique, avec mêmes traces d’audit pour les mutations sensibles.

## 5. Stratégie de migration et reprise

La reprise est progressive, auditable et réversible avant la phase de retrait des anciennes colonnes.

1. **Inventaire de référence avant écriture :** sauvegarder le jeu de données, compter lignes/vide/doublons, exporter un rapport anonymisé de valeurs distinctes et lier le rapport à une version de migration. Ne pas déduire les situations réelles de production dans cette proposition.
2. **Créer les référentiels et modèles cibles :** migrations additives, clés stables et contraintes activées après le chargement initial; aucun champ historique retiré à cette étape.
3. **Reprise déterministe :** reprendre les codes expertise/langue connus par correspondance exacte; garder code et provenance. Les valeurs libres ambiguës restent conservées comme historique jusqu’à correction par le consultant; ne pas fabriquer une file de revue par élément. Ne pas découper les champs certification/attestation au séparateur virgule sans confirmation.
4. **Paiements :** importer chaque transaction historique sans rejouer ses effets. Les lignes validées déjà marquées `appliquee_le` gardent cette protection; les périodes historiques sont reconstruites à partir des données disponibles et les écarts sont présentés pour traitement, sans contre-écriture automatique.
5. **Bascule coordonnée des lectures et écritures :** déployer formulaires, services, annuaire, exports/admin et filtres qui utilisent les nouvelles relations. Le texte de synthèse historique devient calculé; éviter les écritures simultanées durables dans l’ancien texte et le nouveau modèle.
6. **Contrôle avant retrait :** comparer comptes et relations source/cible, échantillonner profils et paiements, résoudre les rejets, vérifier permissions, filtres et indicateurs. Garder une période d’observation où anciennes valeurs sont conservées en lecture/audit.
7. **Retirer l’obsolète après accord explicite :** supprimer anciennes colonnes seulement après les contrôles et validation de la bascule; archiver les valeurs originales et les résultats de rapprochement selon la politique retenue.

Les scripts de reprise doivent pouvoir être relancés sans doublonner : clés de rapprochement uniques, transactions atomiques par dossier ou lot, rapport créé/repris/ignoré/rejeté, et reprise idempotente vérifiable. Toute valeur non interprétable reste à revoir plutôt que d’être perdue ou classée arbitrairement.

## 6. Contrôles d’intégrité et observabilité

- Contraintes en base pour codes de référentiel uniques, relations uniques pertinentes, montants positifs, dates valides, statuts et compatibilités type/catégorie; validation formulaire seule insuffisante.
- Contraintes d’idempotence au niveau `PaymentOperation`, `Transaction` et effet de création de période; verrouillage des lignes aux transitions concurrentes.
- Un historique immuable des décisions, validations, suppressions et changements de référentiel : qui, quand, quoi, ancienne/nouvelle valeur, raison et provenance.
- Tableau de contrôle de qualité : doublons, codes inconnus, éléments en attente de vérification, pièces expirées, profils sans donnée filtrable, périodes sans transaction source et transactions sans opération/auteur.
- Rapport de rapprochement périodique entre grand livre, opérations, périodes membres, identifiants et accès effectifs. Les écarts bloquants ont un traitement explicite, pas une correction silencieuse au chargement de page.
- Recherche client testée avec jeu représentatif, filtres ET/OU documentés, règles de visibilité testées et motifs de correspondance lisibles. Pas de score opaque pour combler des données imprécises.
- Index sur clés étrangères, codes, états et dates réellement interrogés; choix d’index confirmé après mesure sur volume prévu.

## 7. Compromis et séquence de réalisation proposée

| Option | Avantages | Coûts / risques | Avis |
|---|---|---|---|
| Garder des champs CSV/JSON comme valeurs maîtres | Migration courte, formulaire simple au départ | Filtrage fragile, sémantique incohérente, provenance et vérification difficiles, doublons et réécritures divergentes | Écarter pour les données répétables et filtrables. |
| Normaliser uniquement expertise/langue, garder certification/secteur/expérience en texte | Réduction partielle du travail | La recherche client reste bruitée sur les dimensions les plus utiles et les preuves restent inexploitables | Transition possible seulement si explicitement temporaire avec date de retrait. |
| Modèles liés + référentiels gouvernés + reprise contrôlée | Recherche fiable, historique, visibilité ciblée et catalogue clair | Migration initiale et besoin de maintenir les référentiels | Recommandé; commencer par expertise, langue, secteur, pays, puis certification et expérience. |
| Un seul gros modèle profil et des colonnes répétées | Peu de jointures au début | Plafond arbitraire d’éléments, colonnes nulles, ajout de migration à chaque nouvelle valeur | Écarter. |

Ordre de réalisation après validation : (1) contrat de données/catalogue et taxonomies; (2) transaction/operation et périodes d’adhésion; (3) services de décision et historiques; (4) relations expertise/langue/secteur/géographie; (5) certification/expérience avec modification libre et historique; (6) nouveaux formulaires et préremplissage; (7) vues annuaire et filtres; (8) reprise, rapprochement et suppression des colonnes après acceptation. Les modifications au modèle financier doivent précéder les changements d’écran qui s’appuient sur son historique.

## 8. Points à valider au lot 5

1. Confirmer la séparation dossier de candidature / périodes d’adhésion et le moment d’attribution de l’identifiant membre.
2. Décider les états de remboursement, correction après activation, période de grâce et acteur qui peut rapprocher un paiement.
3. Valider la granularité des expertises/secteurs, l’échelle de maîtrise et le traitement des nouvelles valeurs.
4. Valider les expériences, certifications et pièces qui peuvent être vérifiées et celles partageables au client.
5. Confirmer les règles qui rouvrent profil, éligibilité ou publication pour chaque type de modification.
6. Attribuer un responsable métier et un gestionnaire à chaque famille de données du catalogue.
7. Approuver les contrôles et critères de succès de la reprise avant toute migration destructive.

Cette proposition clôt la conception du lot 4. Les migrations, changements de modèles, formulaires et contrôles automatisés attendent l’accord documenté du lot 5.
