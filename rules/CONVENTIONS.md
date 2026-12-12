# Conventions AMEE

> Profil : DevOps et Architecte applicatif. Régime : vivant (mis à jour dans le même commit que le code concerné).

## Paramètres du projet
Configuration relevée à l'adoption (déduite du dépôt, à confirmer par le propriétaire), pas l'état du projet.
- Langue du code : mixte (modèles, vues et champs en anglais ; modules et commandes métier en français, avec accents dans les textes affichés). Les documents Markdown gardent leurs accents.
- Vocabulaire du propriétaire : celui des documents existants (conception, parcours, deploy, audit, charte-ui) ; interface : docs/conception/vocabulaire.md. Dans le code, le rôle s'appelle `pourvoyeur`, jamais `client`.
- Stack : Django 5.1 (épinglé), Python 3.13, PostgreSQL, modeltranslation (français et anglais), Tailwind et DaisyUI compilés avec npm dans theme/, tests avec pytest.
- Lecteurs de la documentation : les agents entre les sessions, et le propriétaire en cas de problème.
- Niveau : léger. Type de projet : professionnel (à confirmer). Criticité : standard (à confirmer).
- Hébergement par environnement : développement local sous Windows ; production mutualisée (cPanel, Passenger, sans accès root) chez LWS, voir docs/deploy/.
- Données personnelles : oui (membres, consultants, messages du formulaire de contact). Classification : politique de confidentialité du site et docs/deploy/attentions.md. API exposée : non. Tâches asynchrones : commandes de gestion lancées par cron, pas de file. Réplication : non.
- Palier de supervision : à renseigner.

## Objectif
Faire vivre l'association en ligne : présenter ses publications, gérer adhésions, consultants et pourvoyeurs, avec la vie privée des personnes protégée. Le détail métier est dans docs/conception/ et docs/parcours/.

## Règles propres au projet
Elles existent déjà et restent leur propre source : [Règles pour les lots dans TODO.md](../TODO.md#règles-pour-les-lots) (fin de lot, reprise, nommage, e-mails par amee/courrier.py, test de vocabulaire, pages couvertes par le test de balayage).
- Commits **sans attribution Claude** (règle de TODO.md). Commit et push seulement à la demande du propriétaire.
- Réponses et textes visibles en français.
- Un seul pytest à la fois (une seule base de test) ; ne pas modifier le code pendant une série de tests.
- CSS des espaces connectés : `npm --prefix theme run build`, jamais `manage.py tailwind`. Voir README.md.
- **Filtres et recherches** : dans une barre de filtres ou un formulaire, toute sélection d'une entité déjà disponible en liste (consultant, appel à mission, secteur, zone, organisation, membre) utilise `<select class="js-searchable">` et le composant local `theme/static_src/js/searchable_select.js` (recherche en haut de la liste déroulante, avec `<select>` natif utilisable sans JavaScript). Un champ texte `q` sert uniquement à chercher librement dans du texte, pas à retrouver par nom une entité que l'on peut proposer en liste. Chaque filtre a un libellé visible au-dessus. Une barre de filtres propose « Afficher les résultats » et « Réinitialiser ». Les choix courts d'état ou de catégorie peuvent rester des `<select>` natifs.
- **Pages de liste (espaces migrés)** : filtres dans l'adresse (`GET`), jamais de recherche en direct ; zone de filtres, ligne de résultat (`ui/_barre_resultats.html`, `portals/listes.py` pour les puces et le tri), état vide à trois cas, une action visible par ligne et le reste dans le menu « Actions » (`data-menu`). Les composants (`espace.css`) sont portés par la classe `ds` ; ne pas réutiliser les noms `menu` ni `stack` de daisyUI.

## Socle technique
- Configuration 12-factor : secrets et paramètres hors du code, démarrage refusé si une valeur obligatoire manque.
- Logs structurés en JSON, endpoint /health public minimal.
- Si Django : modèle User personnalisé défini avant la première migration.
- UUID pour les identifiants exposés, dates en UTC au format ISO 8601.
- Monolithe organisé par domaines métier tant que le besoin de séparer n'est pas démontré.

## Stockage et fichiers
- Zones distinctes : assets statiques, médias publics, fichiers privés.
- Jamais de pièce d'identité ni d'export sensible dans une zone publique.
- Contrôles à l'ingestion (type, taille, nom) avant tout enregistrement.

## Code
- La logique métier vit dans des services explicites, pas dans les vues, templates ni serializers.
- Les écritures liées sont atomiques. Les contraintes critiques sont garanties en base quand le moteur le permet.
- Une règle n'existe qu'à un endroit. Pas d'abstraction sans besoin actuel.
- Docstrings sans historique ni date : le pourquoi d'une décision va dans JOURNAL_DECISIONS.md.

## Git
- Un commit par changement logique, message court à l'impératif.
- Une branche par lot, fusionnée dans la branche de base puis supprimée.
- Jamais --no-verify. Aucun commit automatique : seul l'utilisateur ou la règle du projet le déclenche.

## Qualité minimale
- Tester les règles métier, permissions, transactions et contraintes de concurrence.
- Contrôles en local, sans GitHub Actions : suite complète verte et lint propre (ruff) avant tout push, hook de commit actif.
- Aucun secret ni donnée personnelle réelle dans le dépôt.
- Règle métier ambiguë : la rendre visible et demander une décision plutôt que l'inventer.

## Règles promues
Règles issues du journal d'incidents (3 occurrences, ou première occurrence si sécurité ou perte de données). Chaque règle : énoncé sans date, lien vers l'entrée du journal.

## Hors de ce fichier
Règles métier et rôles : docs/conception/ et docs/parcours/. Régimes et journaux : skill regles-docs. Historique et état : TODO.md et JOURNAL_DECISIONS.md.
