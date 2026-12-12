# Conception : messagerie

**État : livré (lot 19), voir [lots livrés 18 à 24](../archive/lots-livres-18-24.md).** Écart : une mission confirmée ou terminée vaut aussi accord de contact. S'appuie sur [identite-visibilite-acces.md](identite-visibilite-acces.md) (registre, profil privé) et [navigation-pourvoyeur.md](navigation-pourvoyeur.md). Vocabulaire : [../vocabulaire.md](../vocabulaire.md) (la messagerie est l'échange entre deux personnes en relation; l'échange avec le Bureau passe par l'assistance).

## Constat (état du code)

- On ne peut écrire qu'à une personne dont la **mise en relation est acceptée** et seuls les rôles consultant et pourvoyeur ont accès à la messagerie.
- La page Messagerie liste les conversations, plus un bloc « Démarrer une conversation » qui ne propose **que des personnes déjà en relation**, sans conversation ouverte.
- **Aucun bouton « Écrire »** n'existe dans l'annuaire, la fiche d'un consultant, la fiche d'un appel ou la liste des mises en relation. Pour écrire, il faut déjà savoir passer par la messagerie.
- Les membres non consultants n'ont pas de messagerie.
- La messagerie du consultant ne reprend pas la notion de **registre** décidée (contacts acceptés et conversations ouvertes).

Le défaut : le point d'entrée est la messagerie elle-même, alors que la personne pense « je veux parler à *cette* personne » depuis l'endroit où elle la voit.

## Principe

**On démarre un message depuis la personne, pas depuis la messagerie.** La messagerie reste l'endroit où l'on retrouve et poursuit ses conversations.

## Qui peut écrire à qui

| De → vers | Condition |
|---|---|
| Consultant ↔ consultant | Mise en relation acceptée (aucune coordonnée partagée) |
| Pourvoyeur ↔ consultant | Mise en relation acceptée |
| Membre non consultant | Pas de messagerie pour l'instant (voir points ouverts) |
| Toute personne → Bureau | Assistance (ticket), jamais la messagerie |

Un **profil privé** ne reçoit de message que de son registre : contacts acceptés et conversations déjà ouvertes. C'est déjà la conséquence de la règle « mise en relation acceptée », à vérifier sur le cas des conversations ouvertes avant le passage en privé.

## Points d'entrée proposés

| Où | Action |
|---|---|
| Fiche d'un consultant (annuaire, réseau) | Si en relation : bouton **Écrire**. Sinon : **Demander une mise en relation** (avec message). |
| Onglet « Mes mises en relation » (pourvoyeur) et « Mes mises en contact » (consultant) | **Écrire** sur chaque relation acceptée |
| Fiche d'un appel à mission, d'une invitation, d'une mission | **Écrire au consultant** concerné |
| Messagerie | Bouton **Nouveau message** : liste de recherche de mes relations acceptées (pas seulement celles sans conversation) |
| Menu consultant | Entrée « Mon réseau » (annuaire des autres consultants) à côté de la messagerie |

Quand une personne n'est pas encore en relation, le bouton ne disparaît pas : il propose la demande de mise en relation, parce que c'est ce que l'usager veut faire.

## Écrans

**Liste** : conversations triées par dernier message, non lus en tête avec pastille, recherche par nom, bouton « Nouveau message ». Une conversation avec une personne devenue privée, bloquée ou restreinte reste en lecture seule avec la raison affichée.

**Fil** : nom et fonction de l'interlocuteur en en-tête, lien vers sa fiche, contexte (appel ou mission concernée) si le fil en vient. Zone de saisie toujours visible.

**Vide** : « Aucune conversation. Trouvez un consultant / Consultez votre réseau pour démarrer. » avec le lien.

## User stories

- En tant que consultant, depuis la fiche d'un autre consultant en relation avec moi, j'écris en un clic.
- En tant que consultant, depuis la fiche d'un consultant inconnu, je demande une mise en relation avec un mot d'introduction.
- En tant que pourvoyeur, depuis la fiche d'un appel, j'écris à un candidat sans quitter le contexte.
- En tant que personne en profil privé, je comprends que seul mon registre peut m'écrire et je le vois sur mon tableau de bord.
- En tant que personne restreinte, je lis mes conversations et je comprends pourquoi je ne peux pas écrire.
- En tant que consultant, je retrouve une relation par son nom depuis « Nouveau message ».

## Recommandations à valider

1. **Bouton « Écrire » partout où la personne apparaît**, plus « Nouveau message » dans la messagerie avec recherche. C'est le correctif principal.
2. **Garder la règle « mise en relation acceptée »** avant tout échange. Elle protège les consultants; le bouton de demande rend l'étape visible et rapide.
3. **Pas de messagerie pour les membres non consultants dans cette version.** Le réseau vise la mise en relation consultant et pourvoyeur; les membres ont l'assistance. À rouvrir si un besoin apparaît.
4. **Pas de messages de groupe, ni de fil par appel à mission** dans cette version. Une conversation = deux personnes, avec le contexte affiché.
5. **Le registre se calcule, il ne se stocke pas** : contacts acceptés + conversations existantes, évalués au moment d'écrire.

## Points ouverts

1. Un pourvoyeur peut-il écrire à un candidat avant toute mise en relation, au seul titre de la candidature reçue ? Recommandation : oui, la candidature vaut accord de contact pour cet appel.
2. Faut-il un indicateur « en ligne » ou « vu à » ? Recommandation : non, pour respecter le choix de discrétion.
3. Les pièces jointes restent-elles autorisées dans toutes les conversations ? (état actuel : oui)
