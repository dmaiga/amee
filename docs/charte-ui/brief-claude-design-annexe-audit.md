# Annexe au brief Claude Design : audit de l'existant

> Pièce jointe **de référence**, à ne lire qu'après le brief ([brief-claude-design-profils.md](brief-claude-design-profils.md)). Elle documente ce que montrent les cinq captures et le code. Les statuts cités sont à corriger selon les valeurs réelles.

**Captures jointes, dans cet ordre** : (1) liste des membres dans la gestion ; (2) tableau de bord de la gestion ; (3) messagerie d'un consultant ; (4) « Mon profil » d'un consultant (prise à zoom réduit : les tailles réelles sont plus grandes) ; (5) « Trouver un consultant » côté pourvoyeur.

### Capture par capture

| Capture | Ce qu'on voit | Ce qu'on attend |
|---|---|---|
| 1. Liste des membres (gestion) | Titre plus petit qu'ailleurs ; quatre boutons de statut ; aucune recherche ; colonnes Organisation (vide partout) et Éligibilité (même valeur partout) inutiles pour trier ; avatars vides ou de couleurs sans lien avec la personne ; même bouton « Voir » sur chaque ligne ; fonds de ligne qui alternent de façon irrégulière | Zone de filtres (recherche libre sur nom ou numéro, Statut, Étape de l'adhésion, Organisation, Éligibilité), nombre de résultats, filtres actifs retirables, colonnes utiles à la décision, avatar en initiales, une action visible plus un menu, actions groupées |
| 2. Tableau de bord (gestion) | Trois grandes cartes à zéro dont une porte un badge « Action rapide » sur « 0 » ; « Aucun incident actif » sans suite ; tuiles de compteurs sans aspect cliquable ; quatre « Raccourcis » qui répètent la barre latérale | Les tâches à traiter d'abord et classées ; un zéro se dit en une phrase (« Rien à traiter ») sans être mis en vedette ; chaque compteur est visiblement un lien ; pas de raccourcis qui doublonnent le menu |
| 3. Messagerie (consultant) | Une conversation sans message listée comme une conversation ; en bas, « Démarrer une conversation » liste chaque organisation avec un bouton « Écrire » (ne tiendra pas à 40 ou 400 contacts) ; « Nouveau message » en haut fait doublon ; colonne étroite au centre, grandes marges vides, barre du haut presque vide | Une liste déroulante recherchable « Écrire à » (relations acceptées), un filtre « Non lus », une recherche dans les messages ; pas de conversation vide dans la liste |
| 4. Mon profil (consultant) | Le profil consultant est caché derrière un second bouton vert « Modifier mon profil consultant » placé loin du bouton « Modifier mon profil » ; la page mélange adhésion, paiements et dossier ; « Aucun paiement » apparaît deux fois ; rien sur visible/privé, disponibilité, complétude, ce que les autres voient | Écran 3 de la section 5 : ce que les autres voient, ce qui est privé, ce qui manque, bascule visible/privé ; adhésion et paiements descendent dans un bloc secondaire ; un seul bouton « Modifier » |
| 5. Trouver un consultant (pourvoyeur) | Deux styles de listes déroulantes côte à côte (chevron fin et triangle natif) ; « Localisation » est un champ texte alors que les zones existent en liste ; une liste « Consultant » dans un annuaire de 40 personnes ; cartes de hauteurs inégales (un titre professionnel passe à quatre lignes), ce qui désaligne « Secteurs » et « Langues » ; la pastille « Disponible : Ouvert opportunités » ressemble à un bouton ; « Confirmé / Junior » en contour, sans lien avec le vocabulaire senior / expert ; titre professionnel en vert comme un lien alors qu'il n'en est pas un ; aucune action visible sur la carte dans la partie haute ; pas de tri ; pas de filtres actifs | Zones et secteurs en `js-searchable`, un seul style de liste, titre professionnel limité à deux lignes, pied de carte aligné, une action principale par carte (Inviter) et le reste en menu, niveau d'expérience en vocabulaire stable, tri, filtres actifs retirables |

### Défauts de contenu : ne pas les reproduire dans les maquettes

Ces défauts relevés sur les captures ont été **corrigés dans le code** (le 2026-12-12), les captures les montrent encore. Les maquettes montrent le texte voulu :
- « EXPERT ROSTER • ID --- », « Diplôme : None », « Localisation : / » : des valeurs vides affichées telles quelles. Prévoir un état « non renseigné » avec un lien « Compléter ».
- Tuile « Le circuit actuel ne précise pas toujours le service en attente » : une phrase de développeur visible par les utilisateurs.
- Sous le nom d'une personne, tantôt le numéro de membre, tantôt « Candidature », alors que le statut affiché est « Actif » partout.

**Ce que le code montre** (balayage des gabarits) :
- 14 pages de liste n'ont aucun formulaire de filtre : membres, pourvoyeurs, organisations, appels et missions, sanctions, incidents, mandats, fonctions du Bureau, groupe de gestion, corbeille et file du courrier côté gestion ; invitations, missions et mises en relation côté pourvoyeur.
- `js-searchable` n'est utilisé que dans 2 gabarits (l'annuaire et la fiche d'un consultant côté pourvoyeur).
- Environ 120 gabarits (gestion et espaces connectés) dépendent de la bibliothèque de composants actuelle.

### Filtres proposés par page (à corriger selon les statuts réels)

| Page | But | Filtres proposés | Action visible par ligne |
|---|---|---|---|
| Membres AMEE (gestion) | Traiter les adhésions en attente | Recherche (nom, numéro, e-mail) ; Statut ; Étape de l'adhésion ; Éligibilité ; Organisation (`js-searchable`) | Examiner |
| Pourvoyeurs d'emploi (gestion) | Valider les organisations | Recherche ; Statut ; Secteur (`js-searchable`) | Examiner |
| Dossiers consultants (gestion) | Examiner les dossiers soumis | Recherche ; Statut du dossier ; Niveau ; Secteur et Zone (`js-searchable`) | Examiner |
| Appels et missions (gestion) | Suivre ce qui est publié et en cours | Recherche ; Type (appel, mission) ; Statut ; Organisation (`js-searchable`) ; Période | Ouvrir |
| Demandes et signalements (gestion) | Traiter les demandes de mise en relation et les signalements | Type ; Statut ; Période | Traiter |
| Tickets d'assistance (gestion) | Répondre au Bureau | Statut ; Catégorie ; Assigné à (`js-searchable`) | Répondre |
| Incidents et Sanctions (gestion) | Instruire et suivre | Statut ; Gravité ou Type ; Personne ou Organisation (`js-searchable`) ; Période | Ouvrir |
| Trouver un consultant (pourvoyeur) | Choisir qui inviter | Recherche (compétence) ; Secteur et Zone (`js-searchable`) ; Niveau ; Disponibilité ; Recommandés seulement | Inviter |
| Invitations et Missions (pourvoyeur) | Savoir qui a répondu, suivre l'avancement | Statut ; Appel à mission et Consultant (`js-searchable`) | Ouvrir |
| Appels à mission (consultant) | Trouver un appel adapté | Recherche ; Secteur et Zone (`js-searchable`) ; Statut de ma candidature | Voir l'appel |
| Invitations et Mises en relation (consultant) | Répondre | Statut (reçue, envoyée, acceptée) ; Organisation (`js-searchable`) | Répondre |
| Réseau (consultant) | Trouver un confrère | Recherche ; Secteur et Zone (`js-searchable`) ; Niveau ; En relation ou non | Écrire |
