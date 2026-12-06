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

- [x] **I1 — Référentiels gouvernés et déclarations répétables** : formulaires, historique et accès Bureau en place; aucune habilitation par groupes spécialisés.
  - [x] Ajouter les modèles de référentiels et de déclarations expertise/langue/secteur/géographie, avec codes stables et unicité par profil.
  - [x] Initialiser uniquement les codes expertise et langue déjà référencés; ne pas convertir les textes libres existants.
  - [x] Ajouter l’admin non destructif et l’historique avant/après des modifications de catalogue.
  - [x] Relier les expertises et langues sélectionnées dans le formulaire consultant à leurs relations, avec niveau par expertise, historisation et retrait réversible.
  - [x] Donner au Bureau et au superadmin l’accès aux catalogues, propositions, déclarations et historiques via leurs accès existants.
  - [x] Relier la décision des propositions à l’admin : acceptation avec création de terme, fusion, refus, motif obligatoire et historique.
  - [x] Supprimer les groupes spécialisés devenus inutiles; le superadmin conserve son accès direct.
  - [x] Ajouter le formulaire consultant de proposition d’un terme manquant, avec détection des doublons, suivi des propositions et décision historisée par le superadmin.
- [x] **I2 — Paiements et périodes d’adhésion**.
  - [x] Ajouter `PaymentOperation`, relier chaque ligne de transaction à une opération, grouper les paiements composés et conserver les métadonnées de réception.
  - [x] Ajouter une clé d’idempotence avec empreinte des données; les rejouements identiques retournent l’opération existante et une clé réutilisée avec d’autres données est refusée.
  - [x] Rattacher chaque ancienne transaction à une opération de reprise individuelle; les anciennes paires ne sont pas regroupées sans preuve de leur lien.
  - [x] Émettre des `MembershipPeriod` à chaque cotisation et reprendre le dernier état date valide existant sans rejouer les anciens paiements.
  - [x] Afficher les périodes au membre et au Bureau; préserver `date_activation`/`date_expiration` comme projection compatible pendant la bascule.
  - [x] Faire passer les parcours de caisse courants par le service atomique; collecter le moyen de paiement et la référence facultative.
  - [x] Retirer l’ancien service de paiement interne inutilisé afin de garder un seul chemin métier.
  - [x] Remplacer la correction par contre-écriture par la suppression d’une écriture erronée; conserver un instantané append-only dans l’application `audit`, consultable par le superadmin seulement.
  - [x] Lorsqu’une écriture de cotisation est supprimée, clôturer sa période d’adhésion; une nouvelle cotisation peut ensuite être saisie normalement.
  - [x] Appliquer les migrations `audit`, `memberships.0004` et roster `0017` à `0019` (application confirmée par l’utilisateur).
- [x] **I3 — Reprise profil et formulaires structurés**.
  - [x] Saisir secteurs et zones via leurs référentiels dans le formulaire consultant; historiser la déclaration et le retrait, sans revue par élément.
  - [x] Garder les anciennes valeurs texte en lecture de compatibilité, les signaler comme historiques et ne plus les réécrire depuis le formulaire.
  - [x] Afficher côté client les données actives et partagées, sous réserve de la validation globale du profil; conserver temporairement les profils encore uniquement historiques.
  - [x] Ajouter la recherche client par zone structurée et conserver le filtre de résidence; éviter les doublons de résultats.
  - [x] Fournir un catalogue initial de secteurs et de zones, avec une saisie « Autre » multi-ligne pour les termes absents; rendre ces valeurs consultables et recherchables.
  - [x] Garder les anciennes saisies telles quelles, sans rapprochement strict ni blocage du consultant.
- [x] **I4 — Certifications et expériences** : modèles et parcours d’ajout/retrait livrés; modification libre après validation initiale, partage selon le choix du consultant. Migration `roster.0016` appliquée par l’utilisateur.
  - [x] Créer les modèles de certification et d’expérience avec dates contrôlées, pièces privées et retrait réversible.
  - [x] Permettre au consultant de créer, modifier et retirer chaque élément séparément sans revue ligne par ligne.
  - [x] Conserver les anciennes certifications/attestations en texte historique sans les convertir automatiquement.
  - [x] Enregistrer l’historique des changements et rendre leur date/auteur visibles au Bureau.
  - [x] Permettre au Bureau de suspendre la visibilité et remettre le dossier complet en vérification avec motif.
  - [x] Partager les certifications non expirées et expériences selon les choix du consultant; garder les justificatifs privés.
- [x] **I5 — Parcours membre et consultant** : prochaines actions par état, validation initiale unique, modifications visibles du Bureau, réexamen explicite si nécessaire et états d’accès lisibles.
  - [x] Retirer la confirmation périodique « Mon profil est à jour », ses rappels automatiques et ses emails.
  - [x] Tracer les modifications du formulaire et des déclarations répétables avec date et auteur; les remonter dans la liste Bureau.
  - [x] Permettre au Bureau de suspendre la visibilité et de redemander une vérification complète avec motif.
  - [x] Garder une prochaine action explicite selon le statut d’adhésion et de candidature consultant.
  - [x] Appliquer la migration `roster.0019` qui retire les champs de rappels périodiques supprimés (application confirmée par l’utilisateur).
- [x] **I6 — Recherche et gouvernance opérationnelle** : filtres client, explication des correspondances, recherche avec les saisies « Autre », droits de gestion et indicateurs utiles de qualité.
  - [x] Ajouter recherche texte, filtre secteur du catalogue et filtre localisation, y compris les valeurs libres « Autre ».
  - [x] Expliquer les critères actifs et le nombre de profils retournés.
  - [x] Ajouter des indicateurs non bloquants sur les termes libres fréquents pour guider les enrichissements de catalogue.
- [x] **I7 — Migration et bascule** : reprise relançable, contrôle des écarts sans blocage automatique, accès, observation et retrait différé des anciennes colonnes.
  - [x] Rendre la reprise du booléen historique d’éligibilité déterministe depuis la décision avant de supprimer le champ, sans échec bloquant sur les écarts.
  - [x] Appliquer les migrations restantes (application confirmée par l’utilisateur); garder les colonnes métier historiques non nécessaires au fonctionnement, pour retrait ultérieur distinct.
