# Ressources UI locales

Cette application Django regroupe Tailwind CSS, DaisyUI et les icônes utilisées par l'espace membre/consultant, l'espace client et le backoffice. Les pages chargent leurs ressources depuis `theme/static/`; aucune feuille Tailwind/DaisyUI ou police/icône de ces espaces ne doit être chargée depuis un CDN.

## Préparer et compiler les ressources

Depuis la racine du dépôt :

```sh
npm ci --prefix theme
npm --prefix theme run build
```

`package-lock.json` fixe les versions. Le script de compilation analyse les gabarits dans `portals/templates/` et `backoffice/templates/`, produit `theme/static/theme/css/app.css` et copie les distributions Font Awesome et Lucide dans `theme/static/theme/vendor/`. Les sources, la configuration et les fichiers statiques générés sont suivis dans Git. `node_modules/` reste local et ignoré.

Pendant le développement, `npm --prefix theme run watch` recompile le CSS à chaque changement de gabarit ou de source CSS.

La police Public Sans est réutilisée depuis `web_public/static/web_public/fonts/`. En production, `collectstatic` rassemble les ressources de l'application avec les autres fichiers statiques.

## Composants de page et de formulaire

Les composants de la charte ([docs/conception/charte-pages-formulaires.md](../docs/conception/charte-pages-formulaires.md)) sont définis dans `static_src/css/app.css` (préfixe `amee-`) : `amee-page`, `amee-page-header`, `amee-section`, `amee-item-card`, `amee-tuile`, `amee-etat-vide`, `amee-actions`, badges `amee-etat-*`, échelle `amee-elev-0` à `3`, tableaux `table-compact`, champs `amee-champ-*`.

- **Cartes et filtres (lot 17)** : `amee-item-card` + `amee-item-media` (cadre 16/9, `amee-item-media-vide` sans image) + `amee-item-corps` + `amee-item-actions` ; `amee-item-sans-media` pour une carte sans visuel (la vue « Liste » de `membres/_affichage.html` passe alors à deux colonnes). Barre de filtres : `<form class="amee-filtres">` avec des `amee-filtre` (libellé `<label for>` + champ `select`/`input`, sans `-sm`) et un `amee-filtre-action` pour le bouton.
- **Sélection d'une entité** : ajouter `js-searchable` au `<select>` et conserver ses `<option>` comme source des valeurs. `static_src/js/searchable_select.js`, copié dans `static/theme/js/` par le build et chargé par les trois gabarits de base, affiche une recherche en haut de la liste déroulante ; sans JavaScript, le select natif reste utilisable. Le libellé `<label for>` pointe vers l'identifiant du select. Les barres de filtres ont les actions « Afficher les résultats » et « Réinitialiser » ; la recherche libre `q` porte sur le contenu, pas sur le nom d'une entité listable. Voir aussi [rules/CONVENTIONS.md](../rules/CONVENTIONS.md).
- **Revue visuelle** : en développement (`DEBUG=True`), `/_interface/composants/` montre chaque composant (`?espace=gestion` pour le backoffice). La page est introuvable hors développement.
- **Formulaires** : `FORM_RENDERER` lit les gabarits du projet ; `theme/templates/django/forms/field.html` et `div.html` rendent `{{ form }}` avec libellé au-dessus, marque « obligatoire », aide et erreur sous le champ (`aria-describedby` relié). Les gabarits qui écrivent `{{ form.champ }}` à la main ne passent pas par là. Les styles de champ ont une spécificité nulle : un widget qui porte déjà ses classes (`input input-bordered`) reste prioritaire.
- **Gabarits partagés** : `ui/formulaire.html` (formulaire simple en une carte), `ui/barre_actions.html`, `ui/etat_vide.html`.
- **Analyse des classes** : `tailwind.config.cjs` liste les gabarits à scanner. Une application dont les gabarits héritent des bases d'espace doit y figurer, sinon ses classes ne sont pas compilées ; un test le vérifie pour les applications actuelles.
- **Après toute modification de classes ou du CSS** : relancer `npm --prefix theme run build` et commiter `static/theme/css/app.css` ; un test échoue si les composants manquent.
- **Liste déroulante + étiquettes** : `theme.widgets.ListeEtiquettes` (choix multiple natif, amélioré par `static_src/js/liste_etiquettes.js`, copié dans `static/theme/js/` par le build). Options : `maximum` (nombre de choix) et `autre` (id d'une zone de texte révélée par le choix « Autre »). Sans JavaScript, la liste à choix multiple native reste utilisable.
- **Classes de composants** : une classe définie dans `@layer components` n'est compilée que si un gabarit la cite. Un composant fabriqué par JavaScript doit donc avoir son modèle HTML dans un gabarit (`<template>`).
- **Contrôle dans un navigateur** : les tests Django vérifient le HTML, pas le JavaScript. Pour un composant interactif, générer la page avec le client de test, l'ouvrir dans Chrome sans tête (`--headless=new --dump-dom`) avec un petit script de contrôle, et lire le résultat.
- **Système des espaces connectés (2026-12-12)** : `static_src/css/espace.css` (importé par `app.css`) porte les jetons (`--bg-page`, `--brand`, `--space-*`…) et les composants, limités à la classe `ds` du `<body>`. `static_src/js/` est copié dans `static/theme/js/` par `npm run build`. Voir [charte-espaces-connectes.md](../docs/charte-ui/charte-espaces-connectes.md).
