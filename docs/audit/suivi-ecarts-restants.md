# Écarts restant à traiter

Mis à jour le 2026-12-04. Ce fichier est la liste de travail courante. Il ne contient **que des tâches encore ouvertes**, classées par priorité. Les anciens audits décrivent l'historique et ne doivent pas être lus comme une nouvelle liste de tâches.

Sources rapprochées : [a-traiter-backend.md](a-traiter-backend.md), [decisions-ecarts-roster.md](decisions-ecarts-roster.md), [dette-technique.md](dette-technique.md), [ecarts-cdc-roster.md](ecarts-cdc-roster.md), [ecarts-docs-code.md](ecarts-docs-code.md), puis les suivis plus récents de [registre-risques.md](registre-risques.md). Quand un ancien constat contredit un suivi récent ou une décision ultérieure, c'est la décision et le suivi récents qui déterminent la tâche restante.

**Règle de suivi :** dès qu'une ligne est réalisée, vérifiée et, lorsqu'une décision est nécessaire, validée par toi, elle est **supprimée de ce fichier**. Il n'y a pas de section « fait ». Tu prends les décisions métier et de publication indiquées ci-dessous ; les correctifs techniques peuvent être préparés avant ta validation.

## P1 — À régler avant la mise en production

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| APDP | Obtenir le récépissé demandé à l'APDP puis renseigner sa référence exacte dans les informations du site. La politique de confidentialité indique actuellement que la démarche est en cours. | Le numéro et la portée du récépissé sont vérifiés à réception, sans annoncer une conformité non confirmée. |
| Exploitation | Configurer et vérifier sur LWS les tâches planifiées (purge, levée de suspension, rappels, newsletter) et effectuer le contrôle de déploiement sur l'environnement cible. | Les commandes s'exécutent selon le calendrier retenu et `check --deploy` ne présente pas d'avertissement inexpliqué. |

## P2 — Important après les blocages

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Mise en contact | Donner au Bureau une vue des demandes de contact, avec statut, filtres et éléments permettant de repérer un abus. | **Tu valides les informations utiles au Bureau.** Les rôles non autorisés ne voient pas ces données. |
| Roster, aide au Bureau | Définir la liste des consultants actifs et sollicités destinée au Bureau (colonnes, filtres, période), puis la réaliser si elle est retenue. | **Tu valides son contenu.** Aucun classement ou recommandation automatique n'est ajouté sans décision. |
| Roster, référentiel | Revoir les 20 mots-clés d'expertise utilisés à l'inscription et corriger la liste si nécessaire. | **Tu valides le vocabulaire métier.** Les options proposées aux consultants correspondent aux domaines retenus. |
| R09 | Prévoir un renvoi dédié des emails d'accès échoués. | Le renvoi est possible, son échec est visible et il ne crée pas de nouveau compte. |
| Publications et fichiers | Générer les miniatures des images publiques et prévoir leur régénération pour les fichiers existants, sans modifier les originaux importés. | Les cartes chargent une image adaptée ; les originaux et le manifeste des médias importés restent intacts. |
| Formulaires | Réduire l'exposition des CV et diplômes conservés dans les brouillons du navigateur ; étendre la reprise de saisie aux formulaires longs où elle est utile. | **Tu valides la durée de conservation des pièces sensibles.** Le comportement est expliqué dans le formulaire. |
| Organisations | Renseigner les vraies dates d'affiliation avant de réafficher « Membre depuis ». | **Tu fournis ou valides les dates.** Aucune date d'import n'est présentée comme date d'adhésion. |
| Documentation | Mettre `docs/workflow.md` à jour pour l'adhésion et les transactions ; corriger les routes et la connexion dans `docs/backoffice.md` ; relire les autres audits historiques pour éviter de reprendre un écart déjà résolu. | La documentation correspond aux parcours et aux URL actuels. |
| Textes du site | Revoir la FAQ sur les sanctions, la recommandation des consultants et le règlement selon les règles actuelles. | **Tu valides les formulations métier.** La FAQ n'annonce pas de mécanisme abandonné ou absent. |
| Routes | Vérifier les anciennes routes signalées comme mal formées (`gallery_update`, `photo_delete`, paiement bureau, `espace/articke/`) et corriger celles encore actives. | Les URL publiques et internes utiles sont cohérentes ; les liens existants sont testés. |
| R11, R15 | Ajouter des tests de droits et de parcours aux corrections, puis vérifier les écrans principaux sous Django 5.2. | Les tests utilisent une base séparée et ne modifient pas les données importées. |
| R13, contrôle final | À la fin du chantier, vérifier les 13 tables importées avec `scripts/verifier_donnees_importees.py check input/dev_data_baseline_20261204.json` et les 104 médias avec `input/dev_media_baseline_20261204.sha256`. | Aucune valeur métier importée ni aucun fichier d'origine n'a été altéré par les corrections ; tout écart est expliqué avant clôture. |

## P3 — Confort et dette technique

| Réf. | Ce qui reste à faire | Ce que tu valides / critère de sortie |
|---|---|---|
| Comptes | Ne plus révéler à l'inscription qu'une adresse email possède déjà un compte, sans dégrader le parcours de récupération d'accès. | Les réponses publiques ne permettent pas de déterminer si un compte existe. |
| Contenu | Décider si l'email de contact des bureaux d'études est publié ; revoir le compteur de lectures, les titres des photos et l'état de publication des galeries. | **Tu valides ce qui est publié.** Les contenus masqués ne sont pas visibles et les compteurs restent cohérents. |
| Mot du président | Prévoir une validation avant publication ou confirmer le circuit éditorial existant. | **Tu valides qui autorise la publication.** Le contenu ne devient visible qu'après cette étape. |
| Newsletter | Ajouter une version HTML aux emails si la présentation actuelle en texte brut ne suffit pas. | **Tu valides le rendu souhaité.** Les emails restent lisibles en texte brut. |
| R12 | Découper les vues volumineuses et retirer le code mort au fil des corrections. | Comportement inchangé, imports et routes inutiles supprimés. |
| Interface | Faire une revue visuelle sur mobile et bureau du site public après la reprise UI. | **Tu valides le rendu.** Les défauts constatés sont corrigés avant clôture. |
| Fichiers | Décider si une analyse antivirus est nécessaire selon l'hébergement retenu. | **Tu valides la solution d'hébergement et ce contrôle.** La décision est consignée. |
