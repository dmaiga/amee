# Paiements et historique — P4, lot 2

**Périmètre :** lecture statique du parcours d’adhésion/cotisation individuelle, des transactions, des ajustements et des historiques visibles. Ce document décrit le code actuel et ses écarts; il ne modifie ni les règles métier ni les données.

Références principales : [`tresorerie/models.py`](../../tresorerie/models.py), [`tresorerie/services.py`](../../tresorerie/services.py), [`memberships/models.py`](../../memberships/models.py), [`workflow/transitions.py`](../../workflow/transitions.py), [`backoffice/web_views.py`](../../backoffice/web_views.py), [`backoffice/service_paiement.py`](../../backoffice/service_paiement.py), vues et templates de trésorerie, adhésion et espace membre.

## 1. Parcours actuel

| Action | Écriture | Effet métier courant |
|---|---|---|
| Enregistrer un paiement individuel | Crée une `Transaction` `BROUILLON`, puis `valider_transaction` la passe à `VALIDEE` et applique les effets dans la même transaction SQL. | Les formulaires Bureau proposent adhésion, cotisation ou les deux (deux transactions séparées). La saisie d’une cotisation simple cible un membre existant. |
| Paiement `ADHESION` | `Transaction` d’entrée liée au membre et à son email. | Crée le `Membership` s’il manque, attribue l’identifiant membre s’il manque, passe le rôle à `MEMBER`; si le compte n’a pas confirmé son email, génère un mot de passe inconnu puis envoie le lien d’accès. Ne prolonge pas l’accès et ne fait pas à elle seule passer le dossier d’adhésion à `VALIDE`. |
| Paiement `COTISATION` | Transaction d’entrée liée au membre. | Crée au besoin le `Membership`, fixe `date_activation` à aujourd’hui et ajoute 365 jours à la date d’expiration encore valide (sinon à aujourd’hui); le statut passe à `VALIDE`. |
| Dépense | Transaction `SORTIE` créée puis validée par le même service. | Enregistrée dans le grand livre des transactions. |
| Ajustement d’une transaction validée | Nouvelle transaction liée par `transaction_reference`, marquée `est_ajustement`; le montant et le type sont saisis dans le formulaire d’ajustement. | La transaction initiale reste en place. La nouvelle transaction est validée séparément; les effets d’adhésion ne sont appliqués que pour une entrée. |
| Paiement d’organisation | Parcours et méthodes dédiés, selon l’action. | Modifie `Organization` (`est_affilie`, dates de validité); l’organisation n’utilise pas le modèle `Membership`. |

Les principales entrées de paiement sont l’enrôlement Bureau (`enroulement_paiement`), le paiement simple de cotisation, l’activation digitale, et les services `PaiementService`/`TresorerieService`. L’adhésion et la cotisation combinées créent deux transactions indépendantes, sans identifiant commun de reçu ou d’opération dans le modèle actuel.

## 2. Source de vérité observée

| Information affichée ou calculée | Source effectivement utilisée |
|---|---|
| Flux et solde comptable | Somme des `Transaction` `VALIDEE`, séparée par type entrée/sortie. Les transactions annulées et brouillons sont exclues. |
| Paiements affichés au membre | Ses transactions validées de catégorie `ADHESION` ou `COTISATION`, triées par date de transaction. |
| Accès membre actif | `Membership.statut == VALIDE` et `date_expiration >= aujourd’hui`; un statut validé seul ne suffit pas. |
| Roster consultant validable | Identifiant membre présent, adhésion active et décision d’éligibilité satisfaite. Le contrôle de paiement consulte l’identifiant et l’état courant du `Membership`, pas une somme des transactions. |
| Tableau d’enrôlement / relances | Date de la dernière transaction validée de catégorie `COTISATION`; les relances organisation utilisent `COTISATION_ORG` et aussi `Organization.est_actif`. |
| Dernier paiement du détail Bureau | Dernière transaction validée de tout type/catégorie par `date_transaction`, pas nécessairement une cotisation. |
| Identifiant membre | Champ `User.id_membre_association`; généré lors du premier effet d’une transaction d’adhésion ou réparé par commande dédiée selon les transactions. |
| Historique de statut | `StatusTransitionHistory` conserve statut précédent/nouveau, acteur, motif et date pour les transitions qui passent par `transition_status`. |
| Effets d’une transaction rejouée | `Transaction.appliquee_le` est le marqueur idempotent; le service verrouille la transaction et n’applique les effets qu’une fois. Les transactions validées antérieures ont été marquées comme déjà appliquées par migration. |

La transaction est donc la source comptable des montants enregistrés; le `Membership` est la source opérationnelle de l’accès membre. Ces sources sont reliées par le service métier, mais les vues et certains indicateurs les lisent séparément.

## 3. Informations conservées et historique

`Transaction` conserve le type, la catégorie, le montant en FCFA sans décimales, la description, la date comptable, le membre éventuel, l’email payeur, l’organisation éventuelle, l’auteur de création, la date de création, le statut, le lien vers une transaction ajustée et `appliquee_le`.

Le journal générique de transitions conserve l’auteur et le motif de validation/annulation lorsque le statut passe par le service de transition. Les changements de dates et de statut du `Membership` ont une trace dans ce journal seulement quand ils passent eux aussi par ce service. Le dernier validateur affiché sur le modèle d’adhésion est déduit de la transaction de cotisation la plus récente, via `cree_par`.

L’écran de détail d’une transaction expose le payeur, le montant, la catégorie, la date, l’auteur et le statut. Les transactions d’un membre sont visibles dans son espace personnel; le détail Bureau membre n’affiche qu’une dernière transaction. Le modèle a un lien transaction d’ajustement → transaction d’origine, mais l’écran de détail consulté ne présente pas l’ensemble de la chaîne d’ajustement.

## 4. Écarts et cas à arbitrer

1. **Dates divergentes :** `date_transaction` peut être saisie séparément de `cree_le` et `appliquee_le`; les relances et historiques ordonnent par date comptable, tandis que la liste comptable trie par date de création. Un paiement saisi tardivement peut donc occuper des positions différentes selon l’écran.
2. **Adhésion et cotisation non groupées :** l’opération « complète » émet deux transactions sans référence commune; il est difficile de reconstituer l’intention unique et d’annuler/corriger le lot comme une unité.
3. **Rejeu protégé, doublon métier possible :** `appliquee_le` rend idempotente l’application répétée d’une même ligne transactionnelle, mais ne détecte pas deux lignes identiques créées séparément. Le token de session d’un formulaire réduit le double envoi pour une route seulement; il ne constitue pas une clé d’idempotence commune aux services.
4. **Corrections sans contre-écriture standard :** une transaction validée reste verrouillée dans l’admin et se corrige par une transaction liée. Le formulaire permet le type entrée/sortie; une sortie d’ajustement n’annule pas rétroactivement les effets d’accès déjà appliqués. La sémantique comptable et métier d’un ajustement doit être spécifiée.
5. **Annulation limitée :** le graphe d’état permet d’annuler seulement un brouillon; une transaction validée ne peut pas passer à `ANNULEE`. Les effets déjà appliqués ne sont pas compensés par une transition de statut.
6. **Écriture de cotisation depuis une ligne existante :** une seconde cotisation valide ajoute à nouveau 365 jours à l’expiration encore active. Ce renouvellement est attendu, mais l’application répétée de deux transactions distinctes similaires reste deux renouvellements distincts.
7. **Décalage de catégories organisation :** le service et les vues utilisent `ENROLEMENT_ORG` et `COTISATION_ORG`, alors que ces valeurs ne figurent pas dans `Transaction.CATEGORIE_CHOICES` (qui contient `ADHESION` et `COTISATION`). L’enregistrement normal ne lance pas `full_clean`, donc ce décalage peut rester silencieux et affecter les libellés/validations d’admin.
8. **Parcours d’organisation incohérents :** certaines méthodes mettent à jour directement les dates d’affiliation en plus des effets de transaction; elles passent par `enregistrer_paiement` qui valide déjà la ligne. D’autres utilisent des catégories absentes des choix. À un endroit, `PaiementService` crée des catégories génériques `ADHESION`/`COTISATION` pour une organisation, distinctes des catégories organisationnelles filtrées par les relances.
9. **Compte et adhésion dans le parcours d’enrôlement :** `enroulement_paiement` fait un `update_or_create` sur le compte et le dossier avant de créer la transaction. Le formulaire accepte une opération, puis contrôle les montants propres à l’opération dans le bloc de paiement. La portée atomique doit être revue avec celle du formulaire : les écritures compte/dossier sont effectuées avant le `atomic()` local aux transactions.
10. **Métadonnées comptables incomplètes :** pas de moyen de paiement, numéro de reçu/pièce, identifiant externe de paiement, devise stockée, date de réception effective distincte, bénéficiaire/collecteur structuré, ni lien de groupe pour les paiements associés. FCFA est codé en dur dans les vues/templates.
11. **Historique d’accès non équivalent à l’historique de paiement :** le renouvellement écrase les dates d’activation/expiration courantes de `Membership`; la suite des périodes précédentes se déduit indirectement des transactions, sans périodes d’adhésion historisées explicitement.
12. **Auteur non toujours renseigné :** les services habituels transmettent l’utilisateur, mais `cree_par` est nullable et certains services ne le renseignent pas obligatoirement dans toutes les signatures.

## 5. Principes à fixer avant une évolution du schéma

- Distinguer registre comptable immuable, opération de paiement composée, droits d’accès membre et périodes d’adhésion; nommer la source de vérité pour chacun.
- Définir un ajustement comme contre-écriture traçable avec lien et motif obligatoires, et séparer son effet sur le solde de son éventuel effet métier sur l’accès.
- Définir les identifiants d’idempotence pour une opération entière et pour chaque effet, sans confondre répétition technique d’une requête et paiements réellement distincts.
- Normaliser les catégories, types, statuts et transitions, y compris les cas organisationnels; relier les statuts métier au compte et à la période d’adhésion sans les rendre concurrents.
- Définir les données de preuve comptable à conserver et les vues d’historique attendues pour le membre, le Bureau et la Trésorerie.
- Fixer l’atomicité de bout en bout pour compte, dossier, transactions et effets métier; préciser la stratégie de reprise des enregistrements existants avant toute migration.

Ce lot est une cartographie et un diagnostic. Aucun champ, service, état, montant ou dossier existant n’a été modifié.
