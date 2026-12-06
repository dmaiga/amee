# Estimation du rattrapage des audits

Date : 2026-12-04
Périmètre : les six audits préexistants de `docs/audit/`, le code Django correspondant et la reprise du site public décrite dans [audit-ui-site-public.md](audit-ui-site-public.md).
Unité : jour-personne (JP) de réalisation, incluant une vérification ciblée. Fourchettes indicatives, à affiner après validation des décisions du Bureau et examen du site sur navigateur.

> Mise à jour du 2026-12-04 : la reprise typographique du site vitrine a été appliquée et une [charte graphique](../charte-ui/charte-graphique-site-public.md) a été créée. Le coût UI ci-dessous correspond à l'estimation initiale du chantier ; la vérification visuelle sur navigateur reste à réaliser.

## 1. Lecture du reste à faire

Les audits datent principalement des 1er et 2 novembre 2026. Leur texte initial décrit souvent l'état **avant** les quatre phases de correction ; le suivi en fin de `registre-risques.md` décrit les réalisations. Par exemple, la newsletter, la confirmation des inscriptions, le formulaire de contact, les sanctions, les types d'articles et les offres sans échéance sont signalés dans les listes historiques mais figurent comme traités dans ce suivi. Les additionner au chiffrage créerait un doublon.

Le tableau initial du registre conserve également des statuts « Ouvert » pour des risques corrigés ensuite. Ce document propose un chiffrage du **reste identifié**, puis une remise à jour du registre. Il ne constitue pas une recette complète de production.

| Lot | Travail restant retenu | Priorité | Effort |
|---|---|---|---:|
| A. Règlement du roster | Faire valider le texte par le Bureau, le publier, lier la case d'acceptation, enregistrer sa version et traiter les acceptations antérieures. La rédaction juridique et la décision du Bureau restent à leur charge. | Bloquant avant ouverture du roster | 3–5 JP |
| B. Contrôle des informations publiées | Organiser la relecture du résumé public par le Bureau avant publication ; fixer et appliquer la règle sur nationalité/résidence et sur l'email du représentant des bureaux d'études. | Élevée | 3–5 JP |
| C. Suivi des mises en contact | Donner au Bureau une vue des demandes et des abus, avec filtres et droits ; définir les informations utiles à la liste des consultants actifs et sollicités. | Élevée | 3–5 JP |
| D. Fichiers et formulaires | Produire les miniatures et leur régénération ; décider de l'antivirus selon l'hébergement ; limiter la conservation locale des pièces sensibles dans les brouillons et étendre le mécanisme aux formulaires longs utiles. | Moyenne | 3–6 JP, hors intégration antivirus éventuelle |
| E. Contenu et données | Corriger les dates d'affiliation importées avec les vraies dates fournies, décider du traitement des contacts des bureaux, améliorer la gestion des galeries et du contenu éditorial si ces fonctions sont retenues. | Moyenne | 2–4 JP, hors collecte des données et éventuel éditeur riche |
| F. Hygiène et exploitation | Revoir l'énumération d'email à l'inscription, prévoir le renvoi dédié des emails d'accès, valider la matrice des droits, la planification des commandes et les réglages de déploiement ; nettoyer les vues ou gabarits obsolètes. | Élevée avant mise en production | 3–5 JP |
| G. Documentation d'audit | Réconcilier les six fichiers : statut actuel par risque, dates, décisions closes ou ouvertes, liens vers les preuves, réécriture de `docs/workflow.md` et `docs/backoffice.md`. | Élevée | 2–4 JP |
| **Total technique et documentaire** | Hors tâches conditionnelles et décisions externes. | | **19–34 JP** |

Les lots A à F comprennent des tests ciblés des parcours modifiés. Compter **2–4 JP** si l'objectif est seulement de remettre `docs/audit/`, `docs/workflow.md` et `docs/backoffice.md` à jour, sans réaliser les corrections. Les fonctions optionnelles (éditeur riche, antivirus, nouvelles statistiques du Bureau) demandent un cadrage puis un chiffrage distinct. Les demandes de relecture et les données du Bureau peuvent allonger le calendrier sans ajouter autant de jours de développement.

## 2. Synthèse de planification

- **Documentation seule** : 2–4 JP.
- **Rattrapage technique et documentaire identifié** : 19–34 JP.
- **Rattrapage avec harmonisation du site public** : **25–45 JP**, soit environ **5 à 9 semaines pour une personne à temps plein**, hors attente de décisions ou de contenus. La reprise UI de **6–11 JP** est détaillée dans [l'audit dédié](audit-ui-site-public.md). Cette somme couvre le site public ; une refonte visuelle complète des espaces membres et du backoffice demanderait une estimation supplémentaire.

Ordre proposé : règlement et exposition des données ; contrôle du Bureau et préparation de production ; harmonisation UI ; nettoyage éditorial et documentation finale. Le registre des risques devrait être actualisé au début du chantier, car ses statuts initiaux ne reflètent plus les corrections enregistrées en novembre.
