# Vocabulaire de l'interface

Mots à employer à l'écran (menus, titres, boutons, messages, e-mails, notifications, pages légales). Le code garde ses noms internes : le modèle `Mission` est l'**appel à mission**, `ContactRequest` couvre l'**invitation** puis la **mission**, `DemandeContact` est la **mise en relation**. Test de garde : `amee/test_vocabulaire.py`.

Principe : « mission » est réservé au moment où une collaboration concrète démarre. Avant, on parle d'appel à mission, de candidature, d'invitation et de mise en relation.

| Mot retenu | Ce que c'est | À ne plus écrire |
|---|---|---|
| **appel à mission** (public ou privé) | Le besoin publié par un pourvoyeur (modèle `Mission`). Statuts : ouvert, clôturé. | « mission » pour désigner l'offre, « nouveau besoin », « Publier une mission » |
| **candidature** | Un consultant répond à un appel à mission public ou réservé. | « postulation » |
| **invitation** | Le pourvoyeur invite un consultant (retenu ou non) à une mission ; le consultant accepte ou décline. | « sollicitation », « consultant sollicité » |
| **mise en relation** | Le lien accepté entre deux personnes pour échanger : pourvoyeur ↔ consultant (donne accès aux coordonnées et au CV partageable) ou consultant ↔ consultant (aucune coordonnée). | « mise en contact », « demande directe », « demande de contact » |
| **mission** (en cours, terminée) | La collaboration confirmée entre un pourvoyeur et un consultant, après acceptation de l'invitation. | « collaboration » pour l'écran de suivi, « mise en relation effectuée » |
| **réseau** | L'annuaire des autres consultants du roster (côté consultant). Côté pourvoyeur : « Trouver un consultant ». | |
| **connexion** | Réservé à l'identification (« Se connecter », « Connexion »). Jamais pour une relation entre utilisateurs. | « mes connexions » pour des relations |
| **signalement** | Déclaration d'un problème sur une mission, instruite par le Bureau. | |
| **sanction** | Mesure décidée par le Bureau après enquête (surveillance, suspension). | « signalement » pour une sanction |
| **assistance / ticket** | Échange avec le Bureau uniquement. | |
| **messagerie** | Échange entre deux personnes en relation. | |
| **Écrire / Nouveau message** | Démarrer un échange depuis la personne (fiche, appel, invitation, mission) ou depuis la messagerie ; une candidature reçue vaut accord de contact pour cet appel. | « Contacter » pour un message |
| **profil visible / profil privé** | Visible : nom, prénom, photo, titre montrés dans le réseau. Privé : absent des recherches et de l'annuaire, joignable seulement par son registre. | « publier mon profil », « masqué » |
| **registre** | Les contacts acceptés et les conversations déjà ouvertes d'une personne (calculé, jamais stocké). | |
| **groupe de gestion** | Les personnes qui ont accès à la gestion (rôles Administrateur système, Bureau, Comptabilité), à part de leur espace personnel. | « administrateur » pour un membre du Bureau |

Le règlement du roster suit le même vocabulaire. Attention à `roster/reglement.py::VERSION` : la modifier invite tous les consultants ayant accepté une version antérieure à la ré-accepter ; à réserver aux modifications de fond une fois le roster en usage.
