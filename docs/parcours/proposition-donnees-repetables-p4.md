# Proposition de données répétables — P4, lot 3

## Objectif

Construire un socle de données fiable et exploitable par les consultants, les clients, le Bureau et la gouvernance de l’AMEE. Le consultant doit pouvoir décrire son profil avec précision; le client doit pouvoir trouver des profils pertinents avec des filtres cohérents; l’AMEE doit connaître le sens, la source, la qualité et les règles d’usage de chaque donnée.

Cette proposition s’appuie sur [l’inventaire des profils](inventaire-profils-formulaires-p4.md). Elle recommande une cible fonctionnelle pour les données répétables; elle ne modifie pas les modèles actuels et ne lance pas de migration.

## 1. Principes de conception

1. **Un concept métier = une définition et une source identifiables.** Éviter de conserver le même fait sous plusieurs formes indépendantes. Les libellés lisibles et les textes d’affichage sont dérivés des données référencées, pas édités comme une seconde vérité.
2. **Choix guidés, précision libre encadrée.** Utiliser un référentiel commun pour filtrer et comparer; permettre un complément libre lorsque le référentiel ne couvre pas le cas. Le complément n’est pas automatiquement assimilé à une catégorie canonique.
3. **Historiser la déclaration et la vérification.** Distinguer « déclaré par le consultant », « à vérifier », « vérifié », « refusé » et « expiré ». Une valeur non vérifiée ne doit pas être présentée comme certifiée par l’AMEE.
4. **Séparer adéquation et éligibilité.** Les compétences, missions, langues et certifications servent à la recherche et à l’adéquation client. Elles ne changent pas à elles seules les critères d’éligibilité réglementaire, sauf règle métier explicitement validée.
5. **Contrôler la visibilité au niveau de la donnée.** Le profil peut être visible sans exposer employeurs, clients, pièces justificatives ou détails confidentiels. La publication globale du profil et les décisions de contact restent des conditions supplémentaires.
6. **Codes stables, libellés évolutifs.** Les filtres et historiques utilisent des identifiants de référence stables; les libellés, synonymes et descriptions peuvent être améliorés sans casser les dossiers existants.

## 2. Modèles proposés

Les noms ci-dessous décrivent les responsabilités; ils seront ajustés aux conventions du projet à l’étape 4.

| Modèle cible | Relation et données principales | Bénéfice attendu |
|---|---|---|
| `Expertise` (référentiel) | Code stable, libellé, définition, parent éventuel, synonymes, actif/déprécié, version et ordre de présentation. Hiérarchie limitée et administrée (ex. environnement → EIES, audit, biodiversité). | Catégories de recherche partagées entre profils et demandes client, avec concepts proches sans multiplier les variantes de saisie. |
| `ConsultantExpertise` | Lien profil–expertise; niveau déclaré selon une échelle expliquée, années d’expérience dédiées facultatives, contexte ou complément libre, statut de vérification et dates. Unicité profil + expertise. | Plusieurs expertises précises par profil, niveau de détail exploitable et possibilité d’évaluer une spécialité sans compter uniquement sur des mots-clés. |
| `SecteurActivite` (référentiel) et `ConsultantSecteur` | Code stable, libellé, définition et hiérarchie limitée; relation profil–secteur. | Remplacer les listes de secteurs séparées par virgules par des filtres homogènes, tout en gardant une précision libre complémentaire. |
| `ConsultantLangue` + `Langue` | Une ligne par langue, code de langue stable (ISO 639 lorsque pertinent), niveau CECRL ou « maternelle », preuve éventuelle et date de dernière déclaration. Une langue hors référentiel passe par une proposition de nouvelle valeur avant création contrôlée. | Éviter le JSON spécifique au profil et rendre les filtres par langue et niveau directement interrogeables. |
| `ConsultantCertification` | Une ligne par titre/certification : intitulé, organisme émetteur, domaine, date d’obtention, expiration éventuelle, identifiant ou URL de vérification facultatifs, fichier justificatif privé, état déclaré/vérifié/refusé/expiré, vérificateur et dates. | Recherche par certification, vérification, expiration et affichage de plusieurs titres sans texte séparé par virgules. |
| `ConsultantExperience` | Une ligne par mission ou expérience sélectionnée : intitulé de rôle, description expurgée destinée au partage, dates début/fin, secteur(s), expertise(s), pays/zones, employeur/client facultatif et privé par défaut, pièce ou référence interne facultative. | Montrer des preuves concrètes et filtrer par secteur, zone et type de mission sans publier automatiquement les noms de clients. |
| `Pays` / `ZoneGeographique` (référentiel) | Code pays stable (ISO 3166-1), libellé, éventuelle subdivision contrôlée et alias. Les régions non normalisées restent une précision libre clairement étiquetée. | Remplacer les chaînes ambiguës telles que « Afrique de l’Ouest / Mali, Sénégal » par des sélections comparables et filtrables. |

### Découpage à garder explicite

- **Certification, attestation de participation et diplôme ne sont pas synonymes.** Le profil consultant reçoit des enregistrements de certifications/qualifications professionnelles; les diplômes servant à l’éligibilité restent rattachés au dossier d’éligibilité. Si l’AMEE veut exposer d’autres diplômes au-delà du diplôme d’éligibilité, il faudra une décision séparée pour éviter deux dossiers maîtres concurrents.
- **Expérience professionnelle et expérience admissible à l’éligibilité sont deux notions.** `annees_experience_ees` est une donnée utilisée dans l’évaluation actuelle; les expériences détaillées servent à étayer le profil et les recherches client. Le calcul d’éligibilité ne doit pas être déduit automatiquement de la somme des expériences sans règle approuvée.
- **Compétence normalisée et spécialité libre coexistent.** Le consultant peut sélectionner des expertises et ajouter une précision; le texte libre ne devient pas un nouveau terme de filtre tant qu’un responsable de référentiel ne l’a pas examiné.

## 3. Expérience de saisie recommandée

- Ajouter une expertise, langue, certification, expérience ou zone via un formulaire de ligne répétable (« Ajouter un élément »), avec sauvegarde et suppression explicites. Ne plus demander une liste séparée par virgules.
- Présenter une recherche de référentiel avec définitions et exemples, puis un champ « précision complémentaire » distinct. Limiter les longues listes initiales par recherche et suggestions de synonymes.
- Permettre au consultant de marquer une compétence principale, de corriger ses déclarations et de voir l’état de vérification ainsi que la date de dernière mise à jour.
- Enregistrer les unités sans supposer de valeur quand elle est inconnue : une année d’expérience inconnue reste nulle, elle n’est pas interprétée comme zéro. Dates de fin peuvent être vides pour une expérience en cours; les dates impossibles ou incohérentes sont refusées.
- Ne demander une pièce que lorsqu’elle sert réellement à une vérification. Une pièce justificative reste privée par défaut; l’annuaire client reçoit le titre et l’état de vérification uniquement si les règles de partage l’autorisent.
- Conserver un résumé lisible généré pour le profil, mais ne pas l’utiliser comme donnée de filtrage ou de décision. Le résumé doit être recalculable depuis les enregistrements structurés.

## 4. Recherche client et qualité des données

Les filtres de recherche doivent utiliser les relations et les codes du référentiel, jamais analyser des phrases de présentation. La proposition permet notamment les filtres par expertise, niveau déclaré/vérifié, secteur, langue + niveau minimal, pays ou zone, expérience datée et certification valide. Pour chaque filtre, l’étape 4 devra préciser s’il combine les valeurs demandées en **ET** ou en **OU**, comment les synonymes sont traités et comment les profils sans valeur sont classés.

Pour garder le résultat utile et explicable :

- afficher au client pourquoi un profil correspond (expertise, secteur, langue, zone) sans exposer des données privées;
- distinguer explicitement « inconnu/non renseigné » de « aucune expérience »;
- indexer les clés étrangères et les champs réellement filtrés, puis vérifier les requêtes avec un volume proche des données prévues;
- n’indexer ni les textes libres ni les pièces comme s’ils formaient un référentiel fiable;
- conserver l’origine et le niveau de validation des champs qui influencent classement ou filtre;
- mesurer la couverture et la fraîcheur des profils, sans pénaliser silencieusement une personne qui n’a pas renseigné un champ facultatif.

## 5. Catalogue et gouvernance des données

Avant mise en production d’un champ ou d’un filtre, documenter son entrée de catalogue avec :

| Métadonnée | Contenu minimal attendu |
|---|---|
| Nom et définition | Terme métier sans ambiguïté, définition en langage utilisateur et exemples inclus/exclus. |
| Responsable | Propriétaire métier (qui décide du sens) et gestionnaire du référentiel (qui traite les propositions, doublons et dépréciations). |
| Source et provenance | Qui déclare la donnée, dans quel formulaire ou processus, date de collecte et éventuelle source de preuve. |
| Structure et valeurs | Type, cardinalité, unité, référentiel/version, valeurs autorisées et règles de validation. |
| Qualité | Règles de complétude, validité, cohérence, fraîcheur et détection des doublons; indicateurs de couverture. |
| Usage | Écrans, filtres, classement, décisions métier et rapports qui consomment cette donnée. |
| Accès et partage | Rôles autorisés, visibilité consultant/client/Bureau, consentement requis, pièces exclues ou restreintes. |
| Conservation et historique | Durée ou événement de revue, corrections, statut d’obsolescence, provenance des migrations. |

Dans un premier temps, garder les référentiels versionnés dans le code ou des fixtures contrôlées, administrés par le responsable métier; ne pas créer un écran d’administration libre sans circuit de revue. Les propositions de nouvelles expertises, secteurs et langues doivent être rapprochées des synonymes et doublons avant qu’un code stable soit publié. Toute dépréciation garde l’ancien code lisible pour l’historique et le remappe explicitement pour les filtres futurs.

## 6. Revue, visibilité et conséquences métier

- Une nouvelle déclaration reçoit l’état `A_VERIFIER`; le Bureau peut la vérifier, demander une correction ou la refuser avec motif. L’état « vérifié » doit désigner une preuve contrôlée et une méthode de contrôle documentée.
- Une modification d’un fait vérifié remet cet enregistrement en vérification et garde sa version précédente dans l’historique. Les autres éléments vérifiés du consultant ne sont pas invalidés en bloc.
- Les expertises, langues, zones, expériences et certifications n’altèrent pas l’éligibilité réglementaire par eux-mêmes. Seuls les champs explicitement retenus dans la règle d’éligibilité existante réouvrent cette décision.
- Une modification substantielle du contenu public peut demander une revue de profil; l’ajout d’une donnée répétable est d’abord traité par son propre état de vérification. La règle exacte et le statut de publication à appliquer doivent être confirmés dans la proposition d’architecture du lot 4.
- Une donnée visible dans le catalogue interne n’est pas automatiquement partageable. La publication générale du profil, le consentement du consultant, l’accord de contact et les règles de fichiers privés restent cumulés.

## 7. Reprise des données et décisions pour le lot 4

- Garder une copie de la valeur d’origine et sa provenance lors de la reprise; ne pas déduire silencieusement des catégories depuis des phrases ambiguës.
- Migrer automatiquement uniquement les codes de mots-clés et langues qui correspondent sans ambiguïté à un code actuel; contrôler les codes inconnus et les langues libres.
- Transformer les secteurs/zones séparés par virgules en propositions à confirmer, pas en valeurs canoniques certifiées.
- Ne pas découper `certifications` et `attestations` mécaniquement : une virgule peut faire partie d’un intitulé, les concepts se recouvrent, et les champs ne disent pas qui a délivré ni si la preuve a été contrôlée. Prévoir une file de reprise manuelle ou des lignes importées `A_VERIFIER` avec texte original conservé.
- Les expériences détaillées ne peuvent pas être reconstituées depuis les champs agrégés; démarrer les nouveaux enregistrements avec une saisie consultant, sans inventer l’historique manquant.
- Décider au lot 4 du modèle maître des diplômes et de leur relation au `Membership`, du niveau de classification requis, des index, des filtres ET/OU, de l’historique immuable ou versionné, des accès par rôle, ainsi que du volume et de l’outil de traitement des dossiers ambigus.

## Recommandation

Adopter le principe **référentiel contrôlé + enregistrements répétables par profil + précision libre explicitement non normalisée + provenance et état de vérification par élément**. Traiter la gouvernance et le catalogue comme une partie du modèle dès le départ, pas comme une documentation ajoutée après les écrans. Cela améliore la qualité des recherches sans confondre déclaration, preuve et décision métier.

Ce lot livre une proposition de structure et de gouvernance. L’approbation des modèles, des migrations, des accès et des règles de reprise relève de l’étape 4 puis de l’étape 5; aucune migration ni modification de modèle n’est incluse ici.
