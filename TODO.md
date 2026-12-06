# TODO

## P4 — Profils, formulaires et modèles

Ce chantier suit la reprise des tableaux de bord, des parcours et du contexte multi-rôle, désormais validée. Son suivi synthétique figure dans [le registre des écarts restants](docs/audit/suivi-ecarts-restants.md).

### Étape 1 — Inventorier les profils et leurs formulaires

- [ ] Lister les champs de `User`, du profil membre et de `ConsultantProfile` : type, source de vérité, caractère requis, visibilité, permissions et usages dans les parcours.
- [ ] Suivre chaque champ dans les modèles, formulaires, vues, templates, filtres, exports et tâches automatiques; relever les écritures directes et les valeurs calculées.
- [ ] Distinguer les données personnelles librement modifiables des données du dossier consultant dont un changement peut déclencher une réévaluation ou une nouvelle décision.
- [ ] Relever les règles de validation, les champs redondants, les champs texte structurés et les contraintes qui ne sont appliquées que dans l’interface.

### Étape 2 — Examiner l’architecture des paiements et de l’historique

- [ ] Cartographier le parcours adhésion/cotisation : `Membership`, `Transaction`, catégories, statuts, dates, services d’écriture et effets d’une transaction appliquée.
- [ ] Vérifier la source de vérité pour le paiement, l’accès membre, les périodes d’adhésion, les identifiants et les historiques affichés.
- [ ] Décrire les cas d’annulation, correction, renouvellement, paiement répété et transaction déjà appliquée; vérifier qu’ils restent traçables et idempotents.
- [ ] Comparer les informations conservées par les transactions, le dossier d’adhésion et les écrans de suivi, sans ajouter de champs compensatoires.

### Étape 3 — Concevoir les données répétables du profil consultant

- [ ] Examiner les certifications, expériences, expertises, langues et zones géographiques : distinguer les listes contrôlées des précisions libres.
- [ ] Proposer des enregistrements liés pour les éléments répétables et vérifiables (par exemple, une certification par ligne) et un référentiel stable pour les expertises.
- [ ] Définir comment ces données seront saisies, validées, affichées au consultant et partagées au pourvoyeur selon les permissions et le consentement.
- [ ] Définir quels changements affectent l’éligibilité, la validation du profil ou sa publication, et quels changements restent sans effet sur ces décisions.

### Étape 4 — Livrer une proposition d’architecture et de parcours

- [ ] Proposer l’agencement des formulaires membre et consultant, les champs obligatoires/facultatifs, les validations et la prochaine action par état.
- [ ] Proposer les modèles et relations cibles pour les champs répétables, les expertises et le suivi des paiements/historiques.
- [ ] Décrire les règles de migration et de reprise des données existantes, la compatibilité des écrans et les contrôles d’intégrité nécessaires.
- [ ] Présenter les compromis, les risques de sources de vérité concurrentes et la séquence de réalisation; ne lancer aucune migration à cette étape.

### Étape 5 — Faire valider avant l’implémentation

- [ ] Faire valider les champs, les relations, les règles métier et la stratégie de reprise avant de modifier le schéma.
- [ ] Après validation, découper la réalisation en migrations, services métier, formulaires, écrans, historique et contrôles automatisés.
