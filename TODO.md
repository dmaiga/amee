# TODO

## P4 — Implémentation des parcours et reprise des écrans

Références : [cadrage des parcours](docs/parcours/tableaux-de-bord-p4-cadrage.md) et [revue des statuts/transitions](docs/parcours/convention-etat-transitions-p4.md). Les décisions et corrections déjà réalisées (navigation, droits de Finance/Administration, tiroir du backoffice, contrôle du mot de passe, historique d’adhésion dans Mon profil et cohérence des indicateurs) sont retirées de cette liste. Le travail restant couvre les écrans de parcours et la cohérence de leurs cycles de vie.

**Règle de reprise pour chaque étape :** remplacer les blocs anciens ou redondants qui brouillent le parcours; ne laisser à l’écran qu’une version révisée cohérente, avec une prochaine action et sa destination claires.

### Étape 1 — Cadrer les états et données des tableaux de bord

- [x] Cartographier les statuts, rôles attendus, actions et destinations dans le [cadrage P4](docs/parcours/tableaux-de-bord-p4-cadrage.md); séparer missions, candidatures, demandes directes et collaborations.
- [x] Corriger le compteur Bureau des missions (`ACTIVE` au lieu de `OUVERTE`) et les indicateurs membres/collaborations dont les sources étaient incorrectes.
- [x] Retirer les filtres sur le statut inexistant `MissionApplication.TERMINEE`; l’état d’une mission terminée vient de `Mission.statut`.
- [x] Documenter les règles actuelles d’ancienneté et de relance : demande mission `ENVOYE`, relance par le pourvoyeur, intervalle de 48 h après la précédente; aucune qualification de « retard » sans délai de réponse validé.
- [x] Définir l’indicateur membre-consultant comme un nombre de réponses personnelles à donner, jamais comme un retard en l’absence d’échéance.
- [x] Aligner l’accès membre/consultant, le roster publié, les ressources réservées et les indicateurs sur le statut `VALIDE` **et** une date d’expiration valide.
- [x] Annoter les blocs, libellés, règles de visibilité et destinations proposés pour les trois tableaux de bord dans le [cadrage UX](docs/parcours/tableaux-de-bord-p4-cadrage.md).

### Étape 2 — Pourvoyeur : consultants et collaborations

- [x] Recentrer l’accueil sur les consultants suivis, leur disponibilité déclarée, l’état des demandes/collaborations et les réponses attendues.
- [x] Séparer clairement candidature à une offre, demande directe de contact et collaboration acceptée; afficher une action directe par état.
- [x] Garder publication des missions, candidatures reçues et feedback accessibles dans un bloc secondaire.
- [x] Ajouter les nouveautés AMEE publiées en second plan.
- [x] Rendre le bouton de relance disponible après l’intervalle de 48 h, et appeler cette action en POST protégé CSRF au lieu du lien GET actuel.

### Étape 3 — Membre-consultant : adhésion, activité et nouveautés

- [x] Au fil de la reprise, retirer les anciens compteurs, alertes et blocs d’activité qui répètent les mêmes tâches ou masquent le parcours révisé.
- [x] Faire ressortir si la cotisation est à jour et la date utile avant toute échéance; expliquer l’impact réel sur les accès et fournir la prochaine action.
- [x] Regrouper les demandes de collaboration à traiter et permettre de confirmer qu’aucune réponse n’est attendue.
- [x] Montrer séparément le statut du roster et sa prochaine étape; ne pas confondre adhésion active et validation consultant.
- [x] Ajouter les nouveautés utiles de la plateforme (missions, opportunités, ressources, actualités) sans dominer les tâches urgentes.

### Étape 4 — Bureau : réaction rapide et communication

- [x] Supprimer ou regrouper les panneaux hérités qui concurrencent les alertes prioritaires; conserver une seule entrée par action et un accès clair aux listes complètes.
- [x] Construire le haut du tableau de bord autour des incidents/litiges/réexamens qui exigent une action rapide, avec accès direct aux dossiers.
- [x] Placer ensuite communications, activité récente et raccourcis vers les fonctions utilisées par le Bureau.
- [x] Ajouter les décisions d’adhésion et de roster, puis les dossiers qui attendent COMPTA, le membre ou le Conseil; garder un libellé neutre pour les adhésions si le service attendu n’est pas modélisé.
- [x] Indiquer le rôle/service attendu quand il est connu; ne jamais afficher le nom d’une personne assignée dans le tableau de bord.
- [x] Maintenir les chiffres de synthèse financiers visibles; réserver le bouton **Détails** et l’accès aux opérations à COMPTA et SUPERADMIN.

### Étape 5 — Relier les écrans de parcours

- [x] Remplacer les libellés concurrents des deux actions consultant côté pourvoyeur afin de distinguer l’invitation de mission de l’accès direct aux coordonnées.
- [x] Ajouter au Bureau une vue de suivi des demandes directes de mise en contact et des abus signalés, avec filtres indépendants et droits Bureau.
- [x] Relier le statut retenu d’une candidature à la création d’une invitation de mission, puis distinguer invitation, acceptation et collaboration dans les espaces pourvoyeur et consultant.
- [x] Faire afficher la prochaine étape et ramener après les actions vers le bon détail (mission, invitation ou collaboration); séparer les filtres des candidatures, contacts de mission et demandes directes.
- [x] À la clôture d’une mission, terminer ses collaborations actives sans écrire un statut inexistant dans les candidatures; conserver la fin de mission dans `Mission.statut`.

### Étape 6 — Revue des statuts et contrats de transition

Cadrage détaillé et questions d’architecture : [convention-etat-transitions-p4.md](docs/parcours/convention-etat-transitions-p4.md). Cette étape précède la validation multi-rôle pour éviter de figer les écrans sur un cycle de vie incomplet.

- [x] Inventorier les valeurs de la base locale accessible; aucun état hors choix observé sur cet échantillon. Refaire l’inventaire sur la base de production ou sauvegarde représentative avant déploiement.
- [x] Définir le graphe d’éligibilité distinct du profil : option 1/refus/soumission au Conseil, puis résultat Conseil option 2 ou non-éligible; imposer date, auteur/référence, motif et opérateur au résultat Conseil.
- [x] Réserver la saisie au rôle Bureau; le Conseil étant hors plateforme, conserver son auteur/résolution en texte et enregistrer le compte Bureau qui consigne la décision.
- [x] Garder les statuts propres à leur modèle, relier candidature et invitation par FK lors d’une sélection, retirer le booléen de collaboration redondant et garder expiration d’adhésion comme condition calculée.
- [x] Raccorder l’historique et les commandes pour `ClientProfile.statut_onboarding`, `User.statut_qualite`, demandes directes, newsletter, adhésion, profil roster, incidents, paiements et éligibilité; les décisions passées restent consultables et les réévaluations sont journalisées.
- [x] Rendre `seed_members_be` idempotente et sans email : ignorer intégralement les comptes existants, créer atomiquement les comptes absents et passer par les services de paiement, d’éligibilité et de transition.
- [x] Vérifier les frontières de permission des transitions : vues métiers par rôle et actions Django Admin protégées pour Finance, Bureau, roster et inscription client; créations initiales exclues.
- [x] Préparer les migrations de schéma et la normalisation exacte de `Mission.TERMINEE ` et `IncidentReview.EN_ANALYSE`; migration non appliquée en production. Contrôler les valeurs restantes sur données représentatives avant déploiement.
- [x] Afficher et filtrer `MISSION_CLOTUREE` dans le suivi pourvoyeur, le détail de mission et le suivi consultant; empêcher de proposer une invitation après clôture.
- [ ] Terminer la revue écran par écran des compteurs, filtres, libellés, notifications et prochaines étapes pour les autres cycles.
- [x] Faire de `eligibilite_decision` la source de vérité : la migration réaligne automatiquement `eligibilite_validee` avant de supprimer le booléen redondant.
- [ ] Refaire l’inventaire sur une sauvegarde de production avant déploiement; la migration n’a été appliquée qu’à la base locale.
- [ ] Valider les transitions permises/interdites, répétitions, rôles non habilités, migrations et états orphelins; compléter après raccordement des modèles restants.

### Étape 7 — Contexte multi-rôle et validation UX

- [ ] Pour une personne active au Bureau et membre-consultant, ouvrir le backoffice Bureau par défaut après connexion et fournir un passage évident vers l’espace personnel.
- [ ] Rendre le changement d’espace perceptible par le libellé et le code couleur de l’en-tête; conserver des tableaux de bord et tâches distincts.
- [ ] Après l’étape 6, vérifier les trois tableaux sur mobile et bureau, les liens de chaque compteur/action et la visibilité selon les rôles; faire valider les parcours avant clôture.
