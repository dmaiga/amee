"""Champs de formulaire du système de composants des espaces connectés (conteneur `.ds`).

`{% champ form.titre %}` écrit le bloc `.field` : libellé au-dessus, marque « obligatoire », champ avec ses classes
(`input` ou `select`), aide, erreur reliée par `aria-describedby`. Les gabarits écrits à la main avec `{{ form.champ }}`
n'ont pas ces classes ; ce rendu les ajoute sans toucher aux formulaires utilisés ailleurs.
"""
from django import forms, template
from django.template.loader import render_to_string

register = template.Library()


@register.simple_tag
def champ(bound, large=False, recherche=False, aide=None, facultatif=False):
    """Bloc `.field` d'un champ lié. `large` : sur deux colonnes ; `recherche` : liste déroulante recherchable."""
    widget = bound.field.widget
    est_liste = isinstance(widget, forms.Select) and not isinstance(widget, forms.SelectMultiple)
    invalide = bool(bound.errors)
    classes = "select" if est_liste else "input"
    if est_liste and recherche:
        classes += " js-searchable"
    if invalide:
        classes += " is-invalid"
    if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect, forms.CheckboxSelectMultiple)):
        classes = ""
    decrit = []
    texte_aide = aide if aide is not None else bound.help_text
    if texte_aide:
        decrit.append(f"{bound.auto_id}-aide")
    if invalide:
        decrit.append(f"{bound.auto_id}-erreur")
    attrs = {}
    if classes:
        attrs["class"] = classes
    if decrit:
        attrs["aria-describedby"] = " ".join(decrit)
    if invalide:
        attrs["aria-invalid"] = "true"
    return render_to_string("ui/_champ_ds.html", {
        "bound": bound,
        "champ_html": bound.as_widget(attrs=attrs),
        "large": large,
        "facultatif": facultatif,
        "aide": texte_aide,
        "case": isinstance(widget, forms.CheckboxInput),
    })


@register.inclusion_tag("ui/_resume_erreurs.html")
def resume_erreurs(form, titre):
    """Résumé des erreurs en tête de formulaire : un lien par champ vers son champ, sans doublon."""
    erreurs = []
    for nom, liste in form.errors.items():
        if nom == "__all__":
            erreurs.extend({"ancre": "", "message": m} for m in liste)
        else:
            champ_lie = form[nom]
            erreurs.append({"ancre": champ_lie.auto_id, "message": liste[0], "libelle": champ_lie.label})
    return {"erreurs": erreurs, "titre": titre}


@register.simple_tag(takes_context=True)
def adresse_page(context, numero):
    """Adresse de la page courante pour la page `numero`, tous les autres paramètres conservés."""
    from urllib.parse import urlencode

    requete = context["request"]
    garde = [(k, v) for k, valeurs in requete.GET.lists() for v in valeurs if k != "page"]
    garde.append(("page", numero))
    return requete.path + "?" + urlencode(garde)


@register.filter
def resume_liste(texte, combien=2):
    """« Français (courant), Anglais, Bambara, Arabe » -> « Français, Anglais +2 » : les noms seuls, `combien` au plus."""
    import re
    noms = [re.sub(r"\s*\(.*?\)", "", part).strip() for part in (texte or "").split(",")]
    noms = [n for n in noms if n]
    combien = int(combien)
    if len(noms) <= combien:
        return ", ".join(noms)
    return f"{', '.join(noms[:combien])} +{len(noms) - combien}"
