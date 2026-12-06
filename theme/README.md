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
