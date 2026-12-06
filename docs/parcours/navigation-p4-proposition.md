# Proposition d'arborescence de navigation — P4

**Statut : proposition à relire et modifier.** Elle part des parcours validés, des vues actuelles et de tes consignes. La navigation sera intégrée seulement après validation de cette arborescence.

## Décisions de structure intégrées

- Mettre **Accueil** en premier, puis **Contenus et communication**, car le CMS est l'espace backoffice le plus utilisé.
- Placer **Adhésions** avant **Membres**. Les dossiers d'adhésion sont l'endroit des actions de validation; les dossiers des membres déjà enregistrés servent surtout à consulter et modifier leurs informations, sans action directe.
- Faire suivre ces rubriques de **Pourvoyeurs** et **Consultants** : j'interprète « venant après adhésion » comme cet ordre dans le menu. Si tu voulais dire autre chose, tu peux corriger cette ligne.
- Réserver **Comptabilité** à COMPTA et SUPERADMIN, et **Administration** à SUPERADMIN. BUREAU et COMPTA gardent les mêmes vues et les mêmes actions dans les autres rubriques.
- Employer des libellés courants et simples; l'équipe s'habituera au vocabulaire proposé.

## Principes

- Organiser les entrées par tâche, pas par nom technique de vue ou d'application.
- Garder les actions fréquentes visibles et à deux clics au plus du tableau de bord.
- Afficher les groupes et les entrées selon le rôle et l'étape du parcours.
- Montrer une seule entrée pertinente lorsqu'un membre devient consultant; ajouter les fonctions consultant à son espace existant au lieu de créer un second compte ou un second espace.
- Placer les compteurs sur les tâches qui attendent une action : adhésions, dossiers roster, candidatures, sollicitations, paiements et retours.
- Un lien masqué n'est pas une protection d'accès : le serveur doit aussi refuser les actions non autorisées.

## 1. Backoffice

### Proposition de menu

- **Accueil**
  - Tableau de bord — priorités et compteurs adaptés au rôle.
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
- **Comptabilité** *(COMPTA et SUPERADMIN)*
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
| Accueil | Vue métier | Même vue et mêmes actions métier | Vue globale |
| Contenus et communication | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Adhésions et membres | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Pourvoyeurs | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Consultants, missions et contacts | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Qualité | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Gouvernance | Mêmes vues et actions | Mêmes vues et actions | Tous les accès |
| Comptabilité | Masqué | Accès | Accès |
| Administration | Masqué | Masqué | Accès exclusif |

### Organisation du travail dans le backoffice

Le tableau de bord mène d'abord aux éléments à traiter. Une adhésion acceptée passe ensuite à COMPTA pour le paiement; le dossier ne mélange pas examen de l'adhésion et opération comptable. Les membres dont l'adhésion est active restent accessibles dans l'annuaire pour consultation ou modification. Les dossiers consultant restent dans la file commune BUREAU/COMPTA, avec leur état d'éligibilité et, si nécessaire, leur transmission au Conseil. Le compte client s'ouvre après confirmation de l'email; le BUREAU ou la COMPTA peut ensuite le désactiver selon les règles communes.

## 2. Espace membre et consultant

Le membre et le consultant utilisent le même espace. L'interface montre les fonctions consultant quand le roster est validé et propose la candidature avant cette promotion.

- **Accueil**
  - Tableau de bord et prochaine action
- **Mon compte**
  - Profil personnel
  - Adhésion et cotisation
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

Le menu conserve ses entrées principales avant et après la promotion; le groupe « Activité consultant » apparaît après validation. Les formulaires peuvent rester accessibles depuis le dossier de parcours, plutôt que multiplier les liens dans la navigation.

## 3. Espace pourvoyeur d'emploi / client

- **Accueil**
  - Tableau de bord avec actions en attente et activités récentes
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

## 4. Point à relire

J'ai intégré tes réponses : COMPTA a les mêmes vues et actions que BUREAU dans les rubriques métier, avec la comptabilité réservée à COMPTA; les paramètres du site sont dans Administration pour SUPERADMIN; les candidatures client ont leur propre entrée; « Trouver un consultant » est visible comme action importante.

L'ordre des rubriques après Adhésions reste une proposition de départ; on pourra l'ajuster au fil de l'usage.

## Note de vérification technique

Le menu actuel du backoffice affiche les mêmes liens à tous les rôles, alors que certaines pages refusent ensuite l'accès. La matrice actuelle accorde déjà à BUREAU et COMPTA les mêmes vues/actions dans les zones métier; SUPERADMIN a aussi accès à la trésorerie. La proposition conserve cet accès et réserve l'administration à SUPERADMIN. Il faudra aligner les liens visibles et les permissions serveur pendant l'implémentation.
