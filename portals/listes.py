"""Aides communes aux pages de liste : filtres dans l'adresse, puces de filtres actifs, tri."""
from urllib.parse import urlencode


def adresse_sans(request, *noms):
    """Adresse de la page sans les paramètres `noms` (et sans la pagination), les autres filtres conservés."""
    garde = [(k, v) for k, v in request.GET.lists() for v in v if k not in noms and k != "page"]
    return request.path + ("?" + urlencode(garde) if garde else "")


def puces(request, definitions):
    """Puces de filtres actifs : `definitions` = [(paramètre, libellé du filtre, valeur affichée ou None)].

    Renvoie une liste de dicts {"libelle", "valeur", "retirer"} pour les filtres qui ont une valeur."""
    resultat = []
    for param, libelle, affichage in definitions:
        brut = request.GET.get(param, "").strip()
        if not brut:
            continue
        valeur = affichage(brut) if callable(affichage) else (affichage or brut)
        if valeur is None:
            continue
        resultat.append({"libelle": libelle, "valeur": valeur, "retirer": adresse_sans(request, param)})
    return resultat


LIGNES_PAR_PAGE = 25


def pagine(request, liste, par_page=LIGNES_PAR_PAGE):
    """Page demandée (`?page=`) d'une liste ; une page hors limites donne la dernière ou la première."""
    from django.core.paginator import Paginator

    return Paginator(liste, par_page).get_page(request.GET.get("page"))


def choix(request, param, autorises, defaut=""):
    """Valeur du paramètre si elle est dans `autorises`, sinon `defaut` (jamais de valeur libre)."""
    valeur = request.GET.get(param, "").strip()
    return valeur if valeur in autorises else defaut
