# Brief pour Claude Design : ossature, gabarit de liste et profils

> À coller tel quel dans Claude Design. Le but est une **ébauche** à partir de laquelle on rebondit, pas un rendu final.
>
> **Pièces jointes** : (1) ce brief ; (2) l'[annexe d'audit](brief-claude-design-annexe-audit.md) ; (3) les **5 captures d'écran** de l'existant, dans l'ordre décrit dans l'annexe (essentiel) ; (4) [charte-espaces-connectes.md](charte-espaces-connectes.md) et [charte-graphique-site-public.md](charte-graphique-site-public.md). Ces chartes décrivent **l'existant, pas la cible** : si l'une contredit ce brief (fond crème, barre latérale), le brief l'emporte.

## 1. Ce qu'on demande, en deux temps

**Temps 1, puis arrête-toi et attends mon retour :**
1. Principes visuels en dix lignes.
2. Jetons en variables CSS (couleurs par rôle, typographie, espacements, rayons, ombres), indépendants de la bibliothèque.
3. **L'ossature commune** : en-tête et barre latérale compacte (section 4).
4. **Le gabarit de liste unique** avec ses états vides (section 5). C'est la pièce la plus importante : il sera codé une fois et appliqué à une quinzaine de pages.
5. Un paragraphe : confirmes-tu de garder Tailwind et daisyUI (section 6) ?

**Temps 2, après validation :** composants du profil et les neuf maquettes de la section 7, chacune en ordinateur (1280 px) et téléphone (390 px).

Livre en français. Pour chaque maquette, écris d'abord quatre lignes (section 3).

## 2. Le produit

**AMEE** : Association Malienne des Évaluations Environnementales. Site Django rendu côté serveur (pas d'application monopage) avec un site public et trois espaces connectés :

| Espace | Qui | Ce qu'il y fait |
|---|---|---|
| **Membre / consultant** | Un membre ; un consultant est un membre dont le profil est validé | Son profil, sa visibilité, ses invitations, candidatures, missions, son réseau, sa messagerie |
| **Pourvoyeur d'emploi** | Une organisation qui cherche des consultants | Publie des appels à mission, cherche et invite des consultants, suit les missions |
| **Gestion** | Le Bureau, la comptabilité, un administrateur | Examine adhésions et profils, décide, suit les paiements |

Utilisateurs : bénévoles, consultants indépendants, cadres d'organisations. Souvent sur **téléphone**, connexion parfois lente (Mali), lecture en français.

## 3. Le reproche de fond : l'interface ne sert pas le travail de tous les jours

Une personne vient sur une page pour atteindre un but (traiter les adhésions en attente, trouver un consultant, répondre à un message). Aujourd'hui la page montre des données et des boutons, sans aider à retrouver ni à agir.

**Règle de la page de travail.** Avant chaque maquette, écris quatre lignes : **le but** en une phrase ; **les filtres** qui permettent de l'atteindre ; **l'action principale** (une seule) ; **les actions secondaires** (regroupées). Pas de ligne, pas de maquette.

Corrections attendues, par ordre d'importance :
1. **Aucune liste sans recherche ni filtres**, pensés page par page. Une sélection d'une chose qui existe en liste (consultant, appel, secteur, zone, organisation, membre) est une **liste déroulante avec recherche en haut** (`js-searchable`), jamais un champ texte ; le champ texte sert à chercher dans du texte. Libellé visible au-dessus de chaque filtre, boutons « Afficher les résultats » et « Réinitialiser », filtres actifs retirables d'un clic, nombre de résultats. **Un filtre n'est pas une rangée de boutons** : « Tous / En attente / Validé » devient une liste « Statut » dont les valeurs sont celles de la colonne affichée.
2. **Les actions ne s'affichent pas en grappe.** Par ligne ou carte : une action visible (la plus probable), le reste dans un menu « Actions » avec libellé. Par page : un bouton principal, le reste dans « Plus d'actions ».
3. **Les états vides aident.** Chaque section vide dit ce qu'elle contiendra, pourquoi elle est vide, et quoi faire (action ou lien précis). Trois cas : jamais rien eu (démarrer), filtres trop stricts (réinitialiser), rien à traiter (voici la suite). Jamais un simple « Aucun résultat ».
4. **Le fond crème chaud (`#F7F8F4`) n'est pas compris** : il ne porte aucun sens et jaunit la page. Propose des fonds neutres et dis le rôle de chaque niveau : page, carte, zone en retrait, sélection. Dis où l'accent chaud `#B04A1E` est vraiment utile.
5. **La barre latérale n'est pas compacte ni bien espacée** (section 4).
6. **Les pastilles de compteur** : une pastille veut dire « quelque chose attend ma décision », jamais une information générale. Une seule règle de couleur, lisible sans deviner.
7. **Les lignes de tableau sont trop hautes** (environ 80 px) : propose une hauteur compacte et dis ce qu'on garde par ligne.

## 4. L'ossature commune (à dessiner en premier)

Aujourd'hui, trois en-têtes, trois barres latérales (hauteur d'entrée, police, fond) et trois titres de page différents. L'entrée active est en noir plein dans la gestion et l'espace consultant, et **absente** dans l'espace pourvoyeur. Propose **une seule ossature** : même en-tête (logo, nom de l'espace en texte, notifications, compte), même barre latérale, même titre de page. Ce qui varie par rôle : les entrées du menu et le nom de l'espace.

Barre latérale : compacte, hauteur de ligne et icône réguliers, intitulés de groupe, entrée active claire, pastille, **état réduit** (icônes seules avec infobulle) et **version téléphone**.

## 5. Le gabarit de liste unique

Anatomie, de haut en bas : titre et but en une phrase, bouton principal à droite · zone de filtres · ligne de résultat (nombre, filtres actifs retirables, tri) · actions groupées (visibles quand des lignes sont cochées) · tableau compact, **en cartes sur téléphone** · pagination à 25 lignes · états vides. Sur **téléphone, la zone de filtres est repliable** (« Filtres » avec le nombre de filtres actifs). Les filtres vivent dans l'adresse de la page (partageable, bouton « retour » fonctionnel), sans recherche en direct : on valide avec « Afficher les résultats ». Une page qui a une file à traiter affiche un raccourci « À traiter (5) » au-dessus des filtres, et rien quand il n'y a rien à traiter. La pastille de la barre latérale ouvre la liste déjà filtrée.

Dessine-le avec ses variantes (tableau, cartes, avec ou sans actions groupées) avant tout autre écran.

## 6. Bibliothèque de composants : ma position de départ, à confirmer ou contester

Garder **Tailwind et daisyUI**, ne pas migrer : les défauts viennent de la structure des pages (pas de filtre, actions en grappe, trois ossatures), pas de la bibliothèque, et une migration toucherait environ 120 gabarits sans en corriger aucun. Reprendre des **motifs** de Carbon (tableaux, filtres, actions groupées), GOV.UK (formulaires, erreurs, états vides), Primer (listes, navigation latérale). Contrainte : pages rendues par un serveur, donc ni React ni Vue ; HTML, Tailwind et un peu de JavaScript natif. Si tu vois mieux (Tabler, Flowbite, autre), dis-le **en un paragraphe**, avec la raison et le coût de migration. Pas d'étude comparative exhaustive. **WCAG 2.2 AA est le socle obligatoire** quelle que soit la bibliothèque.

## 7. Les neuf maquettes (temps 2)

1. **Fiche d'un consultant vue par un pourvoyeur** (la plus importante) : décider « j'invite, j'écris ou je demande une mise en relation ».
2. **Carte de consultant dans l'annuaire du pourvoyeur**, et sa version téléphone.
3. **Mon profil de consultant** : ce que les autres voient, ce qui est privé, ce qui manque, bascule visible / privé, disponibilité. Adhésion et paiements dans un bloc secondaire, un seul bouton « Modifier ».
4. **Carte de consultant dans le réseau** : Écrire, Demander une mise en relation, En relation.
5. **Profil d'un candidat sur un appel** (vu par le pourvoyeur) : dossier, pièces, « Retenir et inviter » / « Refuser ».
6. **Profil d'un pourvoyeur** (vu par un consultant invité) : qui, quel appel, accepter ou décliner.
7. **Fiche d'un profil dans la gestion** : dossier d'adhésion et d'évaluation, décisions, historique, notes internes.
8. **Liste des membres dans la gestion** : le gabarit de liste appliqué.
9. **Messagerie, démarrer une conversation** : liste déroulante recherchable « Écrire à » à la place d'une liste de boutons.

**Un profil a quatre niveaux de visibilité** à rendre évidents sans texte lourd :

| Niveau | Contenu | Qui le voit |
|---|---|---|
| Identité de base | nom, prénom, photo, titre professionnel | membres et pourvoyeurs connectés, sauf profil privé |
| Profil consultant | résumé, secteurs, zones, langues, expertises, ancienneté, disponibilité, « Recommandé par l'AMEE » | pourvoyeurs connectés si le profil est visible |
| Coordonnées | e-mail et téléphone professionnels, LinkedIn, CV partageable | seulement **après une mise en relation acceptée par le consultant** |
| Dossier | diplômes, justificatifs, CV d'évaluation, décisions, notes internes, sanctions | la personne et la gestion |

**États à dessiner** : visible · privé · disponible · indisponible · recommandé · en relation · demande envoyée · demande reçue · compte restreint (actions désactivées avec la raison) · candidat retenu / refusé / en attente · profil incomplet · photo absente (initiales) · valeur non renseignée (avec un lien « Compléter », jamais « None » ni un tiret).
**Actions** : Écrire · Demander une mise en relation · Inviter · Retenir et inviter · Refuser · Signaler un problème · Passer en profil privé / Rendre mon profil visible.

## 8. Format de livraison

- **HTML statique avec classes Tailwind (et daisyUI si tu le gardes)**, un fichier par écran, jetons en variables CSS. Cela se traduit directement en gabarits Django.
- Chaque composant : variantes, états (normal, survol, focus, désactivé, erreur), usage, contre-exemple.
- Menu « Actions » et listes déroulantes constructibles en HTML natif (`details`/`summary`, `popover`, `select`) avec un peu de JavaScript natif. **Attention** : `details`/`summary` n'est pas un vrai menu pour le clavier ni les lecteurs d'écran (flèches, Échap, retour du focus) : dis comment tu le complètes.
- Mesures de départ, **toutes contestables** : entrées de barre latérale de 36 px sur ordinateur et 44 px sur téléphone, texte de 15 px, lignes de tableau de 48 à 56 px, fond de page gris froid très clair, sélection en vert très pâle, accent chaud réservé à « Recommandé par l'AMEE ». Une action sur téléphone vise 44 px (WCAG 2.2 AA exige 24 px).
- Dis où tu as hésité, pour que je tranche.

## 9. Ce qui est déjà fixé

- **Technique** : Tailwind 3.4 + daisyUI (thème `amee`), icônes **Lucide**, police **Public Sans** auto-hébergée, aucun CDN.
- **Couleurs actuelles** : action et succès `#297F29` (texte sur blanc `#1E6A1F`), vert profond `#174D3A`, accent `#B04A1E`, fond `#F7F8F4`, surface `#FFFFFF`, bordure `#E5E9E6`, texte `#1C2923` / `#4A5A50`, information `#2563EB`, attention `#A15C00`, erreur `#B42318`.
- **Typographie** : texte courant 16 px minimum, graisses 400 et 500, 600 pour les titres et la navigation active, rien d'utile en 12 px.
- **Accessibilité** : focus visible, jamais l'état par la couleur seule, libellé visible au-dessus de chaque champ.
- **Libellés** : pas d'emoji dans les listes, filtres ni actions ; pas de jargon technique ; verbes concrets sur les boutons.

**Vocabulaire** : dire *appel à mission* (le besoin publié), *candidature*, *invitation*, *mise en relation*, *mission* (seulement une fois la collaboration confirmée), *profil visible / privé*, *Écrire*, *pourvoyeur d'emploi*. Ne pas dire : offre, postulation, sollicitation, mise en contact, demande de contact, publié, masqué, Contacter, client.

**Données réalistes** : Aminata Coulibaly (« Experte en évaluation d'impact environnemental et social », senior, 12 ans, recommandée), Moussa Traoré (hydrogéologue, expert, 18 ans), Kadiatou Camara (chargée d'études, junior, 3 ans), Oumar Sidibé (audit environnemental industriel). Pourvoyeurs : Sahel Mining SA, Direction Nationale de l'Assainissement, Banque de Développement du Sahel. Appels : « Étude d'impact environnemental et social d'une mine d'or », « Plan de gestion environnementale d'un projet routier ». Secteurs : Mines, Eau, Agriculture, Énergie, Infrastructures. Zones : Bamako, Sikasso, Mopti, Kayes. Montants en FCFA, dates en jj/mm/aaaa.

## 10. Ce qu'il me faut en retour à la fin du temps 1

Un document unique : principes, jetons, ossature (en-tête, barre latérale, trois états), gabarit de liste (variantes et trois états vides), ta réponse en un paragraphe sur la bibliothèque, et **les points où tu hésites**.
