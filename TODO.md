# TODO

## P4 — Profils, formulaires et modèles

Ce chantier suit la reprise des tableaux de bord, des parcours et du contexte multi-rôle, désormais validée. Son suivi synthétique figure dans [le registre des écarts restants](docs/audit/suivi-ecarts-restants.md).

### Étape 1 — Inventorier les profils et leurs formulaires

Inventaire statique consigné dans [inventaire des profils et formulaires](docs/parcours/inventaire-profils-formulaires-p4.md).

- [x] Lister les champs de `User`, du dossier d’adhésion `Membership` et de `ConsultantProfile` : type, source actuelle, caractère requis, visibilité, permissions et usages dans les parcours.
- [x] Suivre les champs dans les formulaires, vues, templates, filtres, écritures métier et fichiers privés; relever les projections calculées et les formulaires obsolètes.
- [x] Distinguer les données personnelles modifiables des données du dossier consultant et documenter les changements qui déclenchent resoumission ou réévaluation.
- [x] Relever les règles de validation, recouvrements de données, champs texte libre/structurés et contraintes appliquées uniquement dans les formulaires.

### Étape 2 — Examiner l’architecture des paiements et de l’historique

Cartographie et diagnostic consignés dans [paiements et historique — lot 2](docs/parcours/analyse-paiements-historique-p4.md).

- [x] Cartographier le parcours adhésion/cotisation : `Membership`, `Transaction`, catégories, statuts, dates, services d’écriture et effets d’une transaction appliquée.
- [x] Vérifier la source de vérité pour le paiement, l’accès membre, les périodes d’adhésion, les identifiants et les historiques affichés.
- [x] Décrire les cas d’annulation, correction, renouvellement, paiement répété et transaction déjà appliquée; vérifier qu’ils restent traçables et idempotents.
- [x] Comparer les informations conservées par les transactions, le dossier d’adhésion et les écrans de suivi, sans ajouter de champs compensatoires.

### Étape 3 — Concevoir les données répétables du profil consultant

S’appuyer sur les constats du lot 1 : certifications/attestations ambiguës en texte libre, expertises et langues partiellement structurées, données de diplôme réparties entre adhésion et roster, ainsi que des champs de localisation difficiles à filtrer proprement.

Proposition de données, recherche et gouvernance consignée dans [données répétables du profil consultant — lot 3](docs/parcours/proposition-donnees-repetables-p4.md).

- [x] Poser une base de données fiable, précise et exploitable par tous : aider le consultant à décrire son offre avec précision, permettre au client de faire de meilleures recherches et de meilleurs filtres, et définir le catalogue de données, ses définitions, sa qualité, sa provenance et sa gouvernance.
- [x] Examiner les certifications, expériences, expertises, langues et zones géographiques : distinguer les listes contrôlées des précisions libres.
- [x] Proposer des enregistrements liés pour les éléments répétables et vérifiables (par exemple, une certification par ligne) et un référentiel stable pour les expertises.
- [x] Définir comment ces données seront saisies, validées, documentées dans le catalogue, affichées au consultant et partagées au pourvoyeur selon les permissions et le consentement.
- [x] Définir quels changements affectent l’éligibilité, la validation du profil ou sa publication, et quels changements restent sans effet sur ces décisions.

### Étape 4 — Livrer une proposition d’architecture et de parcours

Proposition d’architecture, parcours et reprise consignée dans [architecture cible et parcours — lot 4](docs/parcours/architecture-parcours-p4.md).

- [x] Proposer l’agencement des formulaires membre et consultant, les champs obligatoires/facultatifs, les validations et la prochaine action par état.
- [x] Proposer les modèles et relations cibles pour les champs répétables, les expertises et le suivi des paiements/historiques.
- [x] Décrire les règles de migration et de reprise des données existantes, la compatibilité des écrans et les contrôles d’intégrité nécessaires.
- [x] Présenter les compromis, les risques de sources de vérité concurrentes et la séquence de réalisation; ne lancer aucune migration à cette étape.

### Étape 5 — Faire valider avant l’implémentation

Dossier d’arbitrage dans [décisions d’architecture — lot 5](docs/parcours/validation-architecture-p4.md), validé sans réserve par l’utilisateur le 06/12/2026.

- [x] Faire valider les champs, les relations, les règles métier et la stratégie de reprise avant de modifier le schéma.
- [x] Après validation, découper la réalisation en migrations, services métier, formulaires, écrans, historique et contrôles automatisés.

### Implémentation P4 — lots de réalisation

- [ ] **I1 — Référentiels gouvernés et déclarations répétables** : en cours.
  - [x] Ajouter les modèles de référentiels et de déclarations expertise/langue/secteur/géographie, avec codes stables et unicité par profil.
  - [x] Initialiser uniquement les codes expertise et langue déjà référencés; ne pas convertir les textes libres existants.
  - [x] Ajouter les permissions séparées de gestion/revue, l’admin non destructif et l’historique avant/après des modifications de catalogue.
  - [x] Relier les expertises et langues sélectionnées dans le formulaire consultant à leurs relations, avec niveau par expertise, historisation et retrait réversible.
  - [x] Créer les groupes de permissions distincts pour gestion du catalogue, revue de propositions et revue de déclarations.
  - [x] Donner au superadmin l’accès direct aux catalogues, aux propositions, aux déclarations et à l’historique, sans l’ajouter à un groupe.
  - [x] Relier la décision des propositions à l’admin : acceptation avec création de terme, fusion, refus, motif obligatoire et historique.
  - [x] Laisser les groupes spécialisés sans compte affecté, conformément à la consigne; le superadmin dispose d’un accès direct aux fonctions de gestion et de revue.
  - [x] Ajouter le formulaire consultant de proposition d’un terme manquant, avec détection des doublons, suivi des propositions et décision historisée par le superadmin.
- [ ] **I2 — Paiements et périodes d’adhésion** : en cours.
  - [x] Ajouter `PaymentOperation`, relier chaque ligne de transaction à une opération, grouper les paiements composés et conserver les métadonnées de réception.
  - [x] Ajouter une clé d’idempotence avec empreinte des données; les rejouements identiques retournent l’opération existante et une clé réutilisée avec d’autres données est refusée.
  - [x] Rattacher chaque ancienne transaction à une opération de reprise individuelle; les anciennes paires ne sont pas regroupées sans preuve de leur lien.
  - [x] Émettre des `MembershipPeriod` à chaque cotisation et reprendre le dernier état date valide existant sans rejouer les anciens paiements.
  - [x] Afficher les périodes au membre et au Bureau; préserver `date_activation`/`date_expiration` comme projection compatible pendant la bascule.
  - [x] Faire passer les parcours de caisse courants et les ajustements par le service atomique; collecter le moyen de paiement et la référence facultative.
  - [x] Retirer l’ancien service de paiement interne inutilisé afin de garder un seul chemin métier.
  - [ ] Décider et implémenter les effets d’une contre-écriture sur une période d’adhésion; les ajustements restent traçables mais ne révoquent pas automatiquement l’accès.
  - [ ] Appliquer les migrations sur la base locale et vérifier le rapprochement avant de basculer les écrans sur l’historique des périodes comme source unique.
- [ ] **I3 — Reprise profil et formulaires structurés** : en cours.
  - [x] Saisir secteurs et zones via leurs référentiels dans le formulaire consultant; historiser la déclaration, le retrait et la remise en revue.
  - [x] Garder les anciennes valeurs texte en lecture de compatibilité, les signaler comme historiques et ne plus les réécrire depuis le formulaire.
  - [x] Afficher côté client uniquement les nouvelles valeurs vérifiées et partagées; conserver temporairement l’affichage des profils encore uniquement historiques.
  - [x] Ajouter la recherche client par zone structurée et conserver le filtre de résidence; éviter les doublons de résultats.
  - [ ] Alimenter les catalogues de secteurs et de zones avec des références gouvernées, puis rapprocher manuellement les anciennes valeurs ambiguës.
- [ ] **I4 — Certifications et expériences** : modèles et parcours d’ajout/retrait livrés; revue historisée et partage client limités aux éléments vérifiés et consentis. Reste à appliquer la migration et valider le rapprochement en base.
  - [x] Créer les modèles de certification et d’expérience avec dates contrôlées, pièces privées et retrait réversible.
  - [x] Permettre au consultant de créer et modifier chaque élément séparément; toute modification repasse en revue.
  - [x] Conserver les anciennes certifications/attestations en texte historique sans les convertir automatiquement.
  - [x] Ajouter la revue unitaire habilitée, avec motif obligatoire pour une demande de correction et historique avant/après.
  - [x] N’afficher aux pourvoyeurs que les certifications non expirées et expériences vérifiées, avec consentement explicite; garder les justificatifs privés.
  - [ ] Appliquer la migration et confirmer en base le stockage privé des preuves ainsi que l’accès aux nouvelles déclarations.
- [ ] **I5 — Parcours membre et consultant** : prochaines actions par état, validations, historiques et états d’accès lisibles.
- [ ] **I6 — Recherche et gouvernance opérationnelle** : filtres client, explication des correspondances, permission de gestionnaire et indicateurs de qualité.
- [ ] **I7 — Migration et bascule** : reprise relançable, rapprochement, contrôle d’accès, observation et retrait différé des anciennes colonnes.
