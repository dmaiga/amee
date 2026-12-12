# Conception : identité, visibilité et accès

**État : livré (lots 21 et 22), voir [lots livrés 18 à 24](../archive/lots-livres-18-24.md).** Écarts avec le texte ci-dessous : le groupe de gestion est la table `AccesGestion` ; la visibilité est `User.profil_prive` et la table `Consentement`, voir [cadrage-modeles-identite.md](cadrage-modeles-identite.md). Ce document remplace la logique « nom et photo masqués par défaut » de [membre-consultant.md](../parcours/membre-consultant.md) et prépare la révision de [bureau-et-roles.md](../parcours/bureau-et-roles.md). Il se précise au fil du temps; les décisions prises et ce qui reste à préciser sont en fin de document.

## Pourquoi cette révision

L'application devient un réseau où les membres se retrouvent. Le nom, le prénom et les informations de base ne sont donc plus des données sensibles à cacher par défaut : ils servent à être retrouvé. Deux défauts d'architecture en découlent :

1. **Identité et pouvoir de gestion sont mélangés.** Le rôle `BUREAU` décide à la fois de ce qu'une personne *est* (consultant, membre) et de ce qu'elle *peut gérer*. Résultat : un consultant du Bureau voit le gabarit du backoffice dans ses pages de consultant (assistance, messagerie, signalement).
2. **Le modèle de données suit les fonctions Django, pas les usages.** Les modèles `User`, `Membership` et `ConsultantProfile` se recoupent, et la confidentialité est réglée champ par champ au lieu de reposer sur une règle simple.

## Principes

1. **Consentement dès le départ.** À l'inscription, la personne accepte que ses informations de base soient partagées avec les autres membres pour qu'on puisse la retrouver. C'est la règle du réseau, énoncée avant la création du compte.
2. **Sortie possible : le profil privé.** La personne peut choisir un profil privé : elle disparaît des recherches et annuaires. Ce choix est réversible et sans pénalité.
3. **Les coordonnées ne sont jamais exposées.** Email, téléphone et CV partageable ne sortent qu'après une mise en relation acceptée par la personne.
4. **Un espace par intention, le pouvoir de gestion à part.** Les pages d'un espace utilisent le gabarit de cet espace. Le droit d'accéder au backoffice est un accès distinct, accordé à un petit groupe nommé.
5. **Se préciser plutôt que tout figer.** On pose maintenant les principes et les niveaux; le détail des champs se règle au fil de l'usage.

## Acteurs

| Acteur | Ce qu'il est | Ce qu'il fait |
|---|---|---|
| Visiteur | Personne sans compte | Parcourt le site public, commence une inscription |
| Candidat | Compte créé, adhésion en cours | Complète son dossier |
| Membre | Adhésion active | Réseau, ressources, articles, opportunités |
| Consultant | Membre promu au roster | Profil consultant, sollicitations, missions |
| Pourvoyeur | Organisation qui cherche des consultants | Missions, invitations, mises en relation |
| Équipe de gestion | **Accès**, pas persona : groupe restreint qui administre l'association | Backoffice par domaine (adhésion, roster, contenu, trésorerie, technique) |

Une même personne peut être consultant *et* membre de l'équipe de gestion. Elle utilise alors deux espaces et une bascule explicite entre les deux.

## Niveaux de visibilité

| Niveau | Contenu | Qui le voit |
|---|---|---|
| Identité de base | Nom, prénom, photo, titre | Les membres connectés, sauf profil privé |
| Profil consultant | Résumé, secteurs, zones, langues, expertises | Pourvoyeurs connectés, si le consultant est visible (jamais en profil privé) |
| Coordonnées | Email, téléphone, CV partageable | Uniquement après mise en relation acceptée |
| Dossier | Pièces d'adhésion, décisions, historique | La personne et l'équipe de gestion concernée |

**Profil privé :** hors système. Absent des recherches, de l'annuaire et du roster, et non contactable par des personnes hors de son registre (voir les décisions).

## User stories

**Inscription et partage**
- En tant que candidat, je lis clairement ce qui sera partagé avant de créer mon compte, pour accepter en connaissance de cause.
- En tant que membre, je passe en profil privé en un geste et je vois tout de suite ce qui change.

**Réseau et mise en relation**
- En tant que membre, je retrouve une personne par son nom pour entrer en contact.
- En tant que consultant, je reçois une demande de mise en relation et je décide de partager ou non mes coordonnées.
- En tant que consultant, je démarre une conversation depuis l'annuaire sans passer par un menu technique.

**Espaces et accès**
- En tant que consultant membre de l'équipe de gestion, je reste dans mon espace consultant quand j'y travaille, et je bascule vers la gestion quand je le décide.
- En tant que consultant ordinaire, je ne vois jamais d'élément du backoffice.
- En tant que membre, je dispose d'une entrée Assistance dans mon espace.
- En tant que responsable, je donne ou retire un domaine de gestion à une personne précise, avec trace d'audit.

## Décisions techniques à prévoir (après validation)

- **Contexte d'espace** : le gabarit est choisi par l'espace demandé (préfixe d'URL ou paramètre de vue), jamais par le rôle. Une seule fonction commune remplace les trois `_base_template` copiés dans `tickets`, `messagerie` et `quality_control`.
- **Accès de gestion** : groupe restreint avec domaines, séparé de `role` et du mandat du Bureau. Migration des comptes `BUREAU`, `COMPTA` et `SUPERADMIN` actuels vers ce groupe.
- **Visibilité** : un seul réglage de profil (visible / privé) à la place de `publication_publique` seul, appliqué de façon uniforme à toutes les recherches. Le consentement est horodaté.
- **Modèles** : clarifier ce qui relève du compte (`User`), de l'adhésion (`Membership`) et du profil consultant, et où vit l'identité de base.

## Décisions prises

1. **Profil privé = hors système.** Une personne en profil privé ne peut pas être contactée par quelqu'un qui n'est pas dans son registre (ses contacts). Son tableau de bord affiche en permanence un message qui le lui rappelle, avec le moyen de revenir en profil visible.
2. **Pas d'exception par lien direct.** Un pourvoyeur ne voit un consultant que s'il n'est pas en profil privé. Un consultant privé ne peut ni être invité ni recevoir de mission.
3. **Le pourvoyeur ne voit que des consultants.** Le réseau met en relation consultant et pourvoyeur, pas pourvoyeur et membre. Les membres non consultants ne sont jamais visibles d'un pourvoyeur.
4. **Le Bureau voit les profils privés** pour gérer l'adhésion, avec trace de chaque consultation.
5. **Groupe de gestion.** Trois rôles seulement, chacun avec une courte description affichée dans l'interface : SUPERADMIN, BUREAU, COMPTA (voir ci-dessous).
6. **Comptes existants : visibles par défaut.**
7. **Pas de nouveau consentement** demandé aux membres existants.

### Groupe de gestion

- Le premier SUPERADMIN est créé par `createsuperuser`. Il ajoute les autres personnes avec leur rôle.
- Une fois dans le groupe, un SUPERADMIN peut changer le rôle des autres. Chaque changement est journalisé. Pour un groupe de quelques personnes, c'est suffisant.
- Une personne du groupe garde son identité de consultant ou de membre; le groupe ne change que son accès à la gestion.
- Un seed (commande de gestion, sur le modèle de `seed_comptes_test`) crée les quatre personnes actuelles du groupe : un SUPERADMIN, deux BUREAU, un COMPTA. Les adresses figurent dans le seed, pas dans ce document.

| Rôle | Description courte pour l'interface |
|---|---|
| SUPERADMIN | Gère les comptes, les rôles et l'accès technique. Consulte l'audit. |
| BUREAU | Décide des adhésions et du roster, publie les contenus. |
| COMPTA | Enregistre et vérifie les paiements et cotisations. |

## Précisions

### Registre

Le registre d'une personne regroupe **les contacts acceptés et les conversations déjà ouvertes**. Le profil privé veut dire : « je ne veux plus être vu par les personnes avec qui je n'ai jamais eu de contact ». Les relations existantes continuent de fonctionner.

### Message du profil privé (ébauche, à corriger)

Affiché en haut du tableau de bord tant que le profil est privé :

> **Votre profil est privé.** Vous n'apparaissez plus dans les recherches ni dans l'annuaire, et seules les personnes de votre registre (contacts et conversations déjà ouvertes) peuvent vous écrire. Les pourvoyeurs ne peuvent ni vous voir ni vous inviter à une mission. [Rendre mon profil visible]

### Bascule entre espaces

Dans la barre latérale, une liste déroulante en haut :
- l'espace actif est affiché avec une bordure;
- les autres espaces auxquels la personne a droit sont proposés dans la liste (Mon espace consultant, Gestion, selon ses accès);
- une personne sans accès à la gestion ne voit qu'un seul espace, donc pas de liste.

Le logo remplace le libellé « (Espace membre-consultant) » dans l'en-tête.

## Reste à faire

Les trois points ouverts sont tranchés. Prochaines conceptions : navigation du pourvoyeur (missions, invitations, messages), messagerie (démarrer un message, entrée par l'annuaire consultant), menu « Nouveau » des contenus, charte des pages (cartes, sections, ombres).
