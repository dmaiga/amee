# Décisions à valider avant implémentation — P4, lot 5

Ce dossier transforme les propositions des lots 1–4 en décisions vérifiables. L’utilisateur a validé l’ensemble des recommandations sans réserve le 06/12/2026. L’implémentation P4 peut commencer selon les lots de réalisation suivis dans `TODO.md`.

## Recommandation d’ensemble

Valider une architecture à **sources de vérité séparées et reliées par des services métier** :

- identité sur `User`;
- dossier d’adhésion sur une candidature, séparée des périodes qui donnent le droit d’accès;
- paiements dans un registre append-only, regroupés par opération et corrigés par contre-écriture;
- profil consultant sur `ConsultantProfile` avec des enregistrements répétables et des référentiels stables;
- provenance, état de vérification, historique et visibilité définis par élément;
- reprise déterministe; aucune valeur ambiguë transformée silencieusement en donnée vérifiée.

## Décisions proposées

| # | Décision à valider | Recommandation | Conséquence principale |
|---|---|---|---|
| 1 | Dossier d’adhésion et droit membre | Garder un dossier de candidature par personne, avec critères et décision; créer une `MembershipPeriod` par période de cotisation admissible. Le paiement des frais d’adhésion n’approuve pas le dossier et ne crée pas seul un droit actif. | L’accès est calculé depuis la période valide; l’historique des périodes n’est plus écrasé. Les règles actuelles sont reprises au moyen d’un service unique. |
| 2 | Paiements groupés et corrections | Ajouter `PaymentOperation` avec clé d’idempotence et lier chaque ligne du registre `Transaction` à une opération. Après validation, une transaction est immuable; correction par ligne inverse liée, auteur et motif obligatoires. | Les opérations adhésion + cotisation sont retraçables comme un ensemble. Le rejeu de la même requête ne prolonge pas deux fois l’accès. Les remboursements/corrections d’accès passent par un service dédié. |
| 3 | Profil répétable et recherche | Référentiels gouvernés pour expertise, secteur, langue et géographie; relations une ligne par profil/élément; niveaux et synonymes documentés; complément libre conservé hors filtres canoniques. Certifications et expériences sont des lignes distinctes. | Les filtres clients s’appuient sur des codes stables et peuvent expliquer la correspondance sans analyser du texte libre. |
| 4 | Déclaration et vérification | Les éléments sont « déclarés » puis, lorsque vérifiables, « à vérifier / vérifiés / à corriger / expirés ». Le consultant ne peut pas s’attribuer l’état vérifié; une modification rouvre la revue de l’élément, pas toutes les décisions du profil. | Les résultats distinguent le déclaratif de la preuve contrôlée; le Bureau a une file de revue. |
| 5 | Éligibilité, validation et publication | Les champs déjà reconnus par la règle d’éligibilité restent les seuls à réouvrir cette décision. Les données de recherche ne modifient pas l’éligibilité; les modifications substantielles du profil sont modérées selon une règle dédiée; consentement de profil et accord de contact continuent de contrôler le partage. | Aucune donnée de recherche ne devient une nouvelle condition d’adhésion sans arbitrage explicite; la visibilité reste cumulée et explicable. |
| 6 | Reprise et compatibilité | Migration additive; codes connus repris uniquement par correspondance exacte; textes ambigus gardés avec provenance et envoyés en revue; aucun effet métier de transaction historique rejoué; bascule coordonnée des lecteurs/écritures avant retrait des anciennes colonnes. | Les données d’origine restent auditables; les profils non rapprochés sont identifiables, sans fausse certitude ni perte silencieuse. |
| 7 | Gouvernance du catalogue | Attribuer un propriétaire métier et un gestionnaire de référentiel; les nouvelles valeurs passent par une proposition et une revue; codes publiés stables, libellés/synonymes versionnés; accès séparé de la modération des profils. | Les termes de recherche ne dérivent pas au gré des saisies, et les définitions/qualités/usages restent documentés. |

## Règles de paiement à arrêter avant développement

La recommandation ne fixe pas à elle seule les choix financiers qui dépendent des règles de l’AMEE. Les valeurs ci-dessous sont proposées comme critères de départ; elles doivent être confirmées ou corrigées :

- montant positif sur chaque ligne; entrée/sortie exprimée par la direction, devise enregistrée explicitement;
- annulation permise avant validation; après validation, contre-écriture liée uniquement;
- correction partielle possible avec motif et plafond cumulé des contre-écritures qui ne dépasse pas le montant d’origine;
- aucune prolongation automatique de cotisation sur une requête déjà traitée; une nouvelle opération volontaire reste un nouveau paiement;
- une contre-écriture comptable n’annule pas mécaniquement un droit déjà consommé; le Bureau applique une décision de période séparée et historisée;
- une période de grâce, un remboursement, un paiement partiel ou une cotisation payée avant l’acceptation exigent une règle confirmée avant activation.

## Critères d’acceptation de la reprise

La reprise ne sera déclarée acceptable que lorsque :

1. chaque profil et transaction source est rapproché à zéro, importé ou explicitement listé comme anomalie à examiner;
2. les nouvelles relations ont des rapports source/cible et les totaux attendus sont comparés;
3. aucune transaction historique n’a rejoué d’effet sur un compte, une période ou un email;
4. les textes ambigus et les pièces non vérifiées restent signalés comme tels et conservent leur source;
5. les cas d’accès membre, d’éligibilité, d’expiration, d’ajustement et de profil multi-rôle sont parcourus manuellement avant bascule;
6. l’annuaire respecte les permissions, filtres, consentements et critères de correspondance convenus;
7. une procédure de retour à l’état précédent est disponible jusqu’à l’approbation du retrait des colonnes historiques.

Les contrôles automatisés correspondants seront spécifiés après validation du modèle; aucun test de données réelles n’est fait dans ce lot documentaire.

## Découpage de réalisation indicatif après validation

1. Référentiels, définitions du catalogue, permissions gestionnaire et historique de modération.
2. Opération de paiement, registre corrigé, idempotence, services d’effets et périodes d’adhésion; contrôles de rapprochement.
3. Relations d’expertise, langue, secteur et géographie; préremplissage et formulaires consultant.
4. Certifications et expériences, pièces privées, vérification unitaire et affichage public contrôlé.
5. Formulaire d’adhésion, affichage des prochaines actions par statut, historique membre et détails Trésorerie.
6. Reprise, filtres de l’annuaire, contrôle d’accès et indicateurs qualité; bascule puis retrait différé des champs historiques.

Chaque lot d’implémentation précisera ses migrations, commandes de reprise relançables, services métier et critères de contrôle avant modification des données.

## Réponse attendue pour clore le lot 5

Une validation globale de la recommandation d’ensemble suffit. Pour les ajustements, indiquer le numéro et la règle souhaitée (par exemple : « je valide tout sauf 2, les remboursements doivent… »). Les points non explicitement confirmés ne seront pas codés comme des décisions métier acquises.
