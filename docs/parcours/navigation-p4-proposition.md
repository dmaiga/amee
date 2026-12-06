# Proposition d'arborescence de navigation — P4

**Statut : révision UI du menu latéral, visibilité de Finance et accès aux paramètres implémentés le 2026-12-06.** Cette arborescence reste la cible pour les entrées métier à compléter; les tableaux de bord sont cadrés séparément dans [le document dédié](tableaux-de-bord-p4-cadrage.md).

## Décisions de structure intégrées

- Mettre **Accueil** en premier, puis **Contenus et communication**, car le CMS est l'espace backoffice le plus utilisé.
- Placer **Adhésions** avant **Membres**. Les dossiers d'adhésion sont l'endroit des actions de validation; les dossiers des membres déjà enregistrés servent surtout à consulter et modifier leurs informations, sans action directe.
- Faire suivre ces rubriques de **Pourvoyeurs** et **Consultants** : j'interprète « venant après adhésion » comme cet ordre dans le menu. Si tu voulais dire autre chose, tu peux corriger cette ligne.
- Afficher **Finance** à COMPTA et SUPERADMIN seulement. SUPERADMIN conserve son accès à la trésorerie sous cette rubrique; **Administration** et les paramètres du site restent réservés à SUPERADMIN.
- Revoir les tableaux de bord des trois espaces selon leurs tâches. Les chiffres de synthèse restent visibles; le lien ou bouton **Détail** vers Finance est réservé aux rôles autorisés.
- Employer des libellés courants et simples; l'équipe s'habituera au vocabulaire proposé.

## Principes

- Organiser les entrées par tâche, pas par nom technique de vue ou d'application.
- Garder les actions fréquentes visibles et à deux clics au plus du tableau de bord.
- Afficher les groupes et les entrées selon le rôle et l'étape du parcours.
- Montrer une seule entrée pertinente lorsqu'un membre devient consultant; ajouter les fonctions consultant à son espace existant au lieu de créer un second compte ou un second espace.
- Placer les compteurs sur les tâches qui attendent une action : adhésions, dossiers roster, candidatures, sollicitations, paiements et retours.
- Un lien **Détail** masqué n'est pas une protection d'accès : le serveur doit aussi refuser les actions non autorisées.

## 1. Backoffice

### Proposition de menu

- **Accueil**
  - Tableau de bord adapté au rôle et aux prochaines actions, avec les indicateurs de synthèse prévus.
  - Le bouton/lien **Détail** des indicateurs financiers mène à Finance et apparaît uniquement à COMPTA et SUPERADMIN.
- **Contenus et communication** *(rubrique prioritaire après l'accueil)*
  - Articles et actualités
  - Opportunités
  - Ressources
  - Galeries
  - Newsletter
- **Adhésions**
  - Dossiers à examiner : accepter ou refuser
- **Membres**
  - Annuaire et dossiers déjà capitalisés : consulter et modifier les informations, sans action directe de validation ou de paiement
  - Bureaux d'études membres
- **Pourvoyeurs**
  - Comptes et coordonnées
  - Comptes désactivés ou à rétablir
- **Consultants**
  - Dossiers du roster à examiner
- **Missions et contacts**
  - Missions
  - Demandes de contact
- **Qualité**
  - Incidents
  - Sanctions et réexamens
  - Retours de mission
- **Gouvernance**
  - Mandats et composition du Bureau
- **Finance** *(COMPTA et SUPERADMIN seulement)*
  - Paiements d'adhésion et cotisations
  - Paiements des organisations
  - Transactions
  - Dépenses
- **Administration** *(SUPERADMIN seulement)*
  - Comptes, rôles et accès
  - Emails en échec et renvoi
  - Réinitialisation ou définition d'un mot de passe
  - Paramètres du site

### Visibilité proposée par rôle

| Groupe | BUREAU | COMPTA | SUPERADMIN |
|---|---|---|---|
| Accueil | File métier et prochaines actions; chiffres de synthèse visibles, sans lien **Détail** Finance | File métier et prochaines actions; chiffres visibles et lien **Détail** Finance | Vue de pilotage; chiffres visibles et liens **Détail** vers Finance et Administration |
| Contenus et communication | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Adhésions et membres | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Pourvoyeurs | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Consultants, missions et contacts | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Qualité | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Gouvernance | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Finance | Masqué | Accès complet | Accès complet, dont trésorerie |
| Administration | Masqué | Masqué | Accès exclusif |

### Organisation du travail dans le backoffice

Le tableau de bord du backoffice mène d'abord aux éléments à traiter : dossiers d'adhésion, candidatures consultant, demandes et contenus à publier. Les chiffres de synthèse, y compris les indicateurs financiers déjà prévus, restent affichés aux rôles concernés. Seul le lien ou bouton **Détail**, qui ouvre les opérations et informations financières, est masqué à BUREAU et aux rôles sans habilitation Finance; il est visible pour COMPTA et SUPERADMIN. Le serveur doit aussi protéger la destination. Une adhésion acceptée passe ensuite à COMPTA pour le paiement; l'examen métier et l'opération comptable restent distincts. Les membres actifs restent accessibles dans l'annuaire. Le compte pourvoyeur s'ouvre après confirmation de l'email; BUREAU ou COMPTA peut ensuite le désactiver selon les règles communes.

### Révision UI du menu latéral

- Réduire la largeur du menu et sa densité visuelle : ajuster la taille des libellés et des icônes, l'espacement vertical et horizontal, ainsi que l'épaisseur des icônes et des séparateurs.
- Appliquer ces règles de taille et d'espacement à la navigation générale des espaces pourvoyeur, membre et consultant, afin d'obtenir une présentation cohérente et lisible.
- Réserver au backoffice (BUREAU, COMPTA et SUPERADMIN) un tiroir latéral rétractable en mode icônes uniquement, avec états `is-drawer-close` et `is-drawer-open` ou un modèle responsive équivalent. En mode ouvert, afficher icône et libellé; en mode fermé, afficher les icônes avec des libellés accessibles (infobulle et nom accessible). Sur petit écran, le tiroir s'ouvre au-dessus du contenu et se referme après navigation.
- Ne pas appliquer le tiroir rétractable propre au backoffice à l'espace pourvoyeur ni aux espaces membre et consultant; ceux-ci gardent une navigation adaptée à leur propre interface.

## 2. Espace membre et consultant

Le membre et le consultant utilisent le même espace. L'interface montre les fonctions consultant quand le roster est validé et propose la candidature avant cette promotion.

- **Accueil**
  - Tableau de bord : état de l'adhésion, prochaine action et accès rapides aux dossiers en cours
- **Mon compte**
  - Mon profil, avec coordonnées et bloc **Adhésion et cotisation**
  - Depuis le bloc : statut expliqué, montants dus ou réglés, historique des paiements et prochaine action (payer, compléter une information ou contacter l'AMEE)
- **Ressources AMEE**
  - Ressources
  - Actualités
  - Opportunités
  - Appels à mission
- **Mon parcours consultant**
  - Pour un membre non consultant : statut d'adhésion, bouton de candidature au roster, dossier et réexamen si refusé
  - Pour un candidat roster : statut d'évaluation et prochaine étape
  - Pour un consultant validé : profil consultant, disponibilité et visibilité
- **Activité consultant** *(consultant validé seulement)*
  - Invitations
  - Demandes de contact
  - Mes missions
  - Évaluations

Le menu conserve ses entrées principales avant et après la promotion; le groupe « Activité consultant » apparaît après validation. L'entrée séparée **Adhésion** est retirée si le bloc Mon profil donne accès aux mêmes informations et actions. L'accès au statut et à l'historique des paiements est une destination consultable depuis ce bloc, pas un simple badge. Sur la page de connexion, les champs mot de passe proposent afficher/masquer; le même contrôle est prévu pour la définition et la réinitialisation du mot de passe. Il ne révèle que la saisie en cours.

La page membre-consultant elle-même est à faire évoluer pour accueillir ce bloc, le suivi détaillé des paiements et les prochaines actions sans créer une entrée de menu supplémentaire.

## 3. Espace pourvoyeur d'emploi / client

- **Accueil**
  - Tableau de bord centré sur les actions en attente et activités récentes : missions, candidatures reçues, demandes de contact, collaborations, documents et retours
- **Missions**
  - Mes missions
  - Créer une mission *(action principale visible)*
- **Candidatures** *(entrée distincte des missions)*
  - Candidatures reçues
- **Trouver un consultant**
  - Recherche par nom, titre professionnel, expertise et localisation
  - Filtres : déjà contactés, nouveaux, recommandés par l'AMEE
- **Contacts et collaborations**
  - Demandes envoyées et réponses reçues
  - Collaborations en cours ou terminées
- **Qualité**
  - Feedbacks à transmettre et historique
- **Mon organisation**
  - Profil et coordonnées

Depuis le profil d'un consultant, le client peut envoyer une demande générale ou la rattacher à une mission. La visibilité des coordonnées et du CV suit les choix du consultant et son acceptation de la demande.

## 4. Suite de conception

Cette ébauche intègre les décisions : Finance est visible pour COMPTA et SUPERADMIN; les paramètres du site sont placés dans Administration pour SUPERADMIN; les tableaux de bord sont révisés pour le pourvoyeur, le membre-consultant et le Bureau; le mot de passe peut être affiché/masqué dans les formulaires; les informations d'adhésion sont intégrées à Mon profil avec le détail des paiements et une prochaine action; la page membre-consultant évolue en conséquence. Les candidatures client ont leur entrée propre et « Trouver un consultant » reste une action importante.

L'ordre des rubriques après Adhésions reste une proposition de départ; on pourra l'ajuster au fil de l'usage.

## Note de vérification technique

Finance et son lien **Détail** sont réservés à COMPTA et SUPERADMIN; Paramètres du site est réservé à SUPERADMIN côté menu et côté serveur. Les chiffres financiers de synthèse restent visibles sur le tableau de bord conformément à la décision retenue. La réorganisation du menu latéral est implémentée; les entrées métier prévues dans cette proposition ne sont pas toutes encore distinctes dans l’application. Le détail de la reprise des tableaux de bord est suivi séparément dans le [cadrage P4](tableaux-de-bord-p4-cadrage.md).
