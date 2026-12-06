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

- [ ] Faire valider les champs, les relations, les règles métier et la stratégie de reprise avant de modifier le schéma.
- [ ] Après validation, découper la réalisation en migrations, services métier, formulaires, écrans, historique et contrôles automatisés.
