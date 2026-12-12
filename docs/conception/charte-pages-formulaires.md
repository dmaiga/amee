# Conception : charte des pages et des formulaires

**État : livré (lots 15 à 17) et reversé dans la [charte des espaces connectés](../charte-ui/charte-espaces-connectes.md) (lot 24), voir [lots livrés](../archive/lots-livres.md).** Complète la [charte des espaces connectés](../charte-ui/charte-espaces-connectes.md), qui pose les principes (jetons, accessibilité, règles de formulaire) sans définir de composants concrets. Une fois validé, le contenu est reversé dans cette charte.

## Constat (état du code)

- Les pages sont assemblées au cas par cas : du texte tombe sur le fond sans zone délimitée, certaines pages empilent plusieurs tableaux, la hauteur et les images des cartes d'articles varient.
- Les formulaires n'ont pas de rendu commun. 182 champs sont écrits à la main dans 27 gabarits; 138 widgets reçoivent leurs classes dans `forms.py` (`input input-bordered w-full`, etc.) et 2 gabarits seulement utilisent `{{ form }}`. Libellés, textes d'aide, champs obligatoires, erreurs et regroupements sont donc refaits ou oubliés à chaque écran, et les formulaires sans classes s'affichent bruts.
- Les piles techniques sont déjà tranchées : Tailwind 3 et DaisyUI 4 compilés localement ([theme/](../../theme/)), thème `amee`, Public Sans auto-hébergée.

## Sur « Material Design »

**Recommandation : ne pas adopter Material (la bibliothèque de Google), en reprendre les principes.** La bibliothèque imposerait son propre système de composants, en concurrence avec DaisyUI, et romprait la décision d'une pile locale unique. Ce qui manque aux écrans, c'est ce que Material formalise : une échelle d'élévation, une échelle d'espacement, des états de champs lisibles et des composants nommés. Tout cela se fait avec DaisyUI et quelques composants maison.

## Principes

1. **Chaque sujet a sa surface.** Une page est un fond neutre qui porte des cartes de section; le texte ne repose jamais directement sur le fond.
2. **Une échelle d'élévation courte** (voir plus bas), utilisée partout de la même façon.
3. **Une échelle d'espacement unique** : multiples de 4 px (Tailwind 1, 2, 3, 4, 6, 8). Pas de marges ad hoc.
4. **Un composant par besoin**, nommé, réutilisé. Un nouvel écran assemble des composants existants.
5. **Un formulaire se rend d'une seule façon**, par un composant partagé, pas champ par champ.

## 1. Anatomie d'une page

```
┌ En-tête de page ───────────────────────────────┐
│ Titre (libellé du menu)        [Action principale]
│ Sous-titre court (facultatif)
└────────────────────────────────────────────────┘
┌ Carte de section ──────────────────────────────┐
│ Titre de section          [Action secondaire]
│ ───────────────────────────────────────────
│ Contenu (liste, tableau, champs, texte)
└────────────────────────────────────────────────┘
┌ Carte de section ──────────────────────────────┐
│ …
```

| Règle | Valeur proposée |
|---|---|
| Largeur de contenu | Formulaires et lecture : 48 rem. Listes et tableaux : pleine largeur de l'espace. |
| Ecart entre sections | 24 px (`space-y-6`) |
| Remplissage d'une carte | 24 px (16 px sur téléphone) |
| Une page | Un titre de niveau 1, un tableau ou une liste par carte |
| Page de lecture longue (article, règlement) | Une carte, texte en colonne de 65 caractères environ |

### Élévation

| Niveau | Usage | Rendu |
|---|---|---|
| 0 | Fond de page | Fond `--bg`, sans ombre |
| 1 | Carte au repos | Surface blanche, bordure fine `base-300`, ombre très légère |
| 2 | Carte survolée, menu déroulant | Ombre moyenne |
| 3 | Boîte de dialogue, notification | Ombre marquée, voile derrière |

### Composants de page

| Composant | Contenu et règle |
|---|---|
| En-tête de page | Titre, sous-titre, une action principale à droite (le menu « Nouveau » pour les contenus) |
| Carte de section | Titre, action secondaire, séparation, contenu |
| Carte d'élément (liste en grille) | Image au ratio fixe, titre, métadonnées, badge, actions. Hauteur identique dans une même ligne. |
| Tuile de chiffre | Valeur, libellé, lien filtré |
| État vide | Icône, une phrase d'explication, l'action utile |
| Badge | Mêmes couleurs partout : brouillon (neutre), programmé (info), publié (succès), attention, erreur |
| Barre d'actions | Alignée à droite : action principale en dernier, secondaires avant |

**Images de liste (articles, galeries) :** cadre au ratio 16/9, `object-fit: cover`, texte de remplacement neutre quand il n'y a pas d'image. Cela règle les images déformées ou mal cadrées dans la liste des articles.

## 2. Formulaires

### Anatomie d'un champ

```
Libellé *                       ← au-dessus, toujours visible, * si obligatoire
[ Champ                       ]  ← hauteur 44 px, bordure visible, focus net
Texte d'aide en gris             ← sous le champ, optionnel
Message d'erreur en rouge        ← sous le champ, en texte, associé au champ
```

Je recommande le **libellé au-dessus**, pas le libellé flottant de Material : plus lisible, plus accessible, et conforme à la charte existante.

| Élément | Règle |
|---|---|
| États | Repos, survol, focus (anneau visible), rempli, erreur (bordure et texte), désactivé, lecture seule |
| Champ obligatoire | Astérisque et mention « obligatoire » pour lecteur d'écran. Les champs facultatifs ne portent rien. |
| Types | Texte, zone de texte, liste, case, interrupteur (pour un réglage immédiat comme la visibilité), choix multiples, date, fichier |
| Fichier | Zone avec nom, taille et types acceptés, aperçu pour une image |
| Erreur | Résumé en haut si le formulaire est long, plus message sous chaque champ; valeurs conservées |

### Anatomie d'un formulaire

- Un formulaire = une ou plusieurs **cartes de section** (« Identité », « Contact », « Documents »), une par sujet.
- Une **barre d'actions** en bas : « Enregistrer » (principale), « Annuler » (secondaire). Collante sur téléphone si le formulaire est long.
- Les actions destructives sont séparées visuellement, avec confirmation.
- Les formulaires à étapes montrent l'étape courante et ce qui reste.
- Largeur maximale 48 rem; deux colonnes seulement pour des champs courts liés (prénom et nom, code et ville).

## 3. Mise en œuvre technique

1. **Jetons et composants dans `theme/static_src/css/app.css`**, avec la couche `@layer components` de Tailwind : `amee-page`, `amee-page-header`, `amee-section`, `amee-item-card`, `amee-actions`, `amee-etat-vide`, niveaux d'élévation (préfixe `amee-`, comme les composants existants). Les couleurs viennent du thème `amee` existant.
2. **Rendu des formulaires par le moteur de Django 5.2** : un moteur de rendu qui lit les gabarits du projet (`FORM_RENDERER` avec `TemplatesSetting`) et redéfinit le gabarit d'un champ (`django/forms/field.html`) et ceux des widgets (`input`, `select`, `textarea`, `checkbox`, `clearable_file_input`). Résultat : `{{ form }}` produit partout le même champ avec libellé, aide, obligatoire et erreurs, **sans retoucher les 27 gabarits d'un coup** et sans classes à répéter dans `forms.py`.
3. **Un gabarit partagé** pour la carte de section de formulaire et un pour la barre d'actions.
4. **Migration progressive**, écran par écran, comme le prévoit déjà `TODO.md`. Les classes posées dans `forms.py` sont retirées au passage; l'ancien rendu continue de fonctionner tant qu'un écran n'est pas migré.
5. **Garde-fous** : le test `amee/test_pages_sans_erreur.py` balaie déjà les pages; on y ajoute un test qui échoue si un champ n'a pas son libellé ou si un gabarit utilise un widget non stylé.

## 4. Ordre de chantier proposé

| Lot | Contenu |
|---|---|
| 1 | Jetons, composants de page, rendu commun des formulaires (sans changer d'écran) |
| 2 | Formulaires prioritaires : connexion, inscription, profil membre et consultant, appel à mission |
| 3 | Pages : cartes d'articles (ratio d'image), listes du backoffice, tableaux de bord |
| 4 | Reste des formulaires et pages, au fil de l'eau |

## Décisions prises

1. **Un seul document pour pages et formulaires, deux lots de code.** Les deux partagent jetons, élévation et composants; les séparer produirait deux styles. Le lot 1 pose les deux.
2. **Pas de bibliothèque Material.** Principes repris : élévation, espacement, états, composants nommés.
3. **Libellé au-dessus du champ**, pas flottant.
4. **Rendu des formulaires par le moteur de Django**, pour migrer sans réécrire les 27 gabarits d'un coup.
5. **Ratio d'image 16/9 imposé** pour les cartes d'éléments.

6. **Backoffice : mêmes composants, plus une variante compacte pour les tableaux.** Mêmes cartes, mêmes formulaires, même élévation. Seule la densité des listes de travail change (lignes de 40 px au lieu de 56 px, texte `sm`), via un modificateur `table-compact` appliqué aux longues listes. Pas de seconde charte : l'effort est faible et le gain se voit sur les écrans les plus utilisés.
7. **Pas de référence externe.** La référence visuelle est la charte du site public et le thème `amee` déjà compilé. La revue visuelle prévue par la [charte des espaces connectés](../charte-ui/charte-espaces-connectes.md) tranche les détails sur écran, à la fin du lot 1.
8. **Mode sombre : hors périmètre.**
