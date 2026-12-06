# Décisions à valider avant implémentation — P4, lot 5

Ce dossier transforme les propositions des lots 1–4 en décisions vérifiables. L’utilisateur a validé l’ensemble des recommandations sans réserve le 06/12/2026. L’implémentation P4 peut commencer selon les lots de réalisation suivis dans `TODO.md`.

## Ajustement de décision demandé par l’équipe — 06/12/2026

La règle de revue par élément et les groupes spécialisés décrits dans la version initialement validée sont remplacés par une organisation plus légère : le Bureau valide le dossier consultant complet à sa soumission initiale; ensuite, le consultant peut modifier son profil sans revalidation automatique. Le Bureau voit les changements et peut suspendre la visibilité et demander une revue complète s’il constate un problème. Tous les membres habilités à l’espace Bureau peuvent intervenir; aucun groupe spécialisé de revue du profil ou du catalogue n’est requis à ce stade.

## Recommandation d’ensemble

Valider une architecture à **sources de vérité séparées et reliées par des services métier** :

- identité sur `User`;
- dossier d’adhésion sur une candidature, séparée des périodes qui donnent le droit d’accès;
- paiements dans un registre append-only, regroupés par opération et corrigés par contre-écriture;
- profil consultant sur `ConsultantProfile` avec des enregistrements répétables et des référentiels stables;
- provenance, historique des modifications et visibilité définis par donnée;
- reprise déterministe; aucune valeur ambiguë transformée silencieusement en donnée vérifiée.

## Décisions proposées

| # | Décision à valider | Recommandation | Conséquence principale |
|---|---|---|---|
| 1 | Dossier d’adhésion et droit membre | Garder un dossier de candidature par personne, avec critères et décision; créer une `MembershipPeriod` par période de cotisation admissible. Le paiement des frais d’adhésion n’approuve pas le dossier et ne crée pas seul un droit actif. | L’accès est calculé depuis la période valide; l’historique des périodes n’est plus écrasé. Les règles actuelles sont reprises au moyen d’un service unique. |
| 2 | Paiements groupés et corrections | Ajouter `PaymentOperation` avec clé d’idempotence et lier chaque ligne du registre `Transaction` à une opération. Après validation, une transaction est immuable; correction par ligne inverse liée, auteur et motif obligatoires. | Les opérations adhésion + cotisation sont retraçables comme un ensemble. Le rejeu de la même requête ne prolonge pas deux fois l’accès. Les remboursements/corrections d’accès passent par un service dédié. |
| 3 | Profil répétable et recherche | Référentiels gouvernés pour expertise, secteur, langue et géographie; relations une ligne par profil/élément; niveaux et synonymes documentés; complément libre conservé hors filtres canoniques. Certifications et expériences sont des lignes distinctes. | Les filtres clients s’appuient sur des codes stables et peuvent expliquer la correspondance sans analyser du texte libre. |
| 4 | Déclaration et historique | Les données sont déclarées par le consultant et historisées. Pas de statut de revue par ligne ni de file de vérification pour chaque modification. | Les équipes peuvent suivre l’évolution sans bloquer les mises à jour courantes. |
| 5 | Validation, restriction et publication | Validation initiale du dossier complet; les changements ultérieurs ne modifient pas automatiquement le statut. Le Bureau peut suspendre la visibilité et demander une nouvelle vérification complète avec motif. | Le consultant tient son profil à jour; la revue est déclenchée seulement quand le Bureau la juge nécessaire. |
| 6 | Reprise et compatibilité | Migration additive; codes connus repris uniquement par correspondance exacte; textes ambigus gardés avec provenance et envoyés en revue; aucun effet métier de transaction historique rejoué; bascule coordonnée des lecteurs/écritures avant retrait des anciennes colonnes. | Les données d’origine restent auditables; les profils non rapprochés sont identifiables, sans fausse certitude ni perte silencieuse. |
| 7 | Gouvernance du catalogue | Conserver des codes stables, les propositions de nouveaux termes et leur historique; les membres du Bureau accèdent aux opérations via leur accès Bureau, sans créer de groupes spécialisés maintenant. | Les termes restent gouvernés sans multiplier les rôles d’administration. |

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
5. les cas d’accès membre, d’éligibilité, d’expiration, de suppression comptable avec audit et de profil multi-rôle sont parcourus avant bascule;
6. l’annuaire respecte les permissions, filtres, consentements et critères de correspondance convenus;
7. une procédure de retour à l’état précédent est disponible jusqu’à l’approbation du retrait des colonnes historiques.

Les contrôles automatisés correspondants seront spécifiés après validation du modèle; aucun test de données réelles n’est fait dans ce lot documentaire.

## Découpage de réalisation indicatif après validation

1. Référentiels, définitions du catalogue, permissions gestionnaire et historique de modération.
2. Opération de paiement, registre corrigé, idempotence, services d’effets et périodes d’adhésion; contrôles de rapprochement.
3. Relations d’expertise, langue, secteur et géographie; préremplissage et formulaires consultant.
4. Certifications et expériences, pièces privées, historique des changements et affichage selon les choix de partage.
5. Formulaire d’adhésion, affichage des prochaines actions par statut, historique membre et détails Trésorerie.
6. Reprise, filtres de l’annuaire, contrôle d’accès et indicateurs qualité; bascule puis retrait différé des champs historiques.

Chaque lot d’implémentation précisera ses migrations, commandes de reprise relançables, services métier et critères de contrôle avant modification des données.

## Réponse attendue pour clore le lot 5

Une validation globale de la recommandation d’ensemble suffit. Pour les ajustements, indiquer le numéro et la règle souhaitée (par exemple : « je valide tout sauf 2, les remboursements doivent… »). Les points non explicitement confirmés ne seront pas codés comme des décisions métier acquises.

## Arbitrages de réalisation — 06/12/2026

- **I2 — Saisie comptable :** après une erreur, le comptable supprime l’écriture; il n’a pas à recréer une contre-écriture d’équilibrage. Une application d’audit conserve l’historique. Si l’écriture a créé une période d’adhésion, celle-ci est clôturée; le comptable peut saisir une nouvelle cotisation.
- **I3 — Termes de profil :** le backend fournit les termes disponibles. Le consultant les sélectionne et peut saisir les valeurs manquantes avec « Autre ». Les anciennes saisies ambiguës ne bloquent pas le parcours et ne font pas l’objet d’un rapprochement strict.
- **I5, I6 et I7 :** réalisation approuvée selon le périmètre du TODO : parcours lisibles, recherche exploitable et migration/bascule contrôlées sans validations répétitives.
