"""Page « Contenus et publications » du back-office (lot 20).

Une seule page pour les cinq familles (articles, opportunités, ressources, galeries, vidéos) : onglets avec
compteurs, recherche par titre, filtres d'état et d'audience, mêmes badges et mêmes actions partout.
Les listes de chaque famille sont cette même page, ouverte sur son onglet.
"""
from datetime import datetime

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import render
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.text import Truncator

from amee.access import area_required
from cms.models import Article, Gallery, Opportunity, Resource, Video

PAR_PAGE = 25

# Onglets, dans l'ordre d'affichage. `nouveau` : nom d'URL de la création.
ONGLETS = [
    ("tout", "Tout", "bo_cms_dashboard", None),
    ("articles", "Articles", "bo_articles_list", "bo_article_create"),
    ("opportunites", "Opportunités", "bo_opportunities_list", "bo_opportunity_create"),
    ("ressources", "Ressources", "bo_ressources_list", "bo_ressource_create"),
    ("galeries", "Galeries", "gallery_list", "gallery_create"),
    ("videos", "Vidéos", "bo_videos_list", "bo_video_create"),
]
NOUVEAU = [
    ("Article", "bo_article_create"),
    ("Opportunité", "bo_opportunity_create"),
    ("Ressource", "bo_ressource_create"),
    ("Galerie", "gallery_create"),
    ("Vidéo", "bo_video_create"),
]
ETATS = [("brouillon", "Brouillon"), ("programme", "Programmé"), ("publie", "Publié")]
AUDIENCES = [("public", "Public"), ("membres", "Membres")]


def _aware(valeur):
    """Date et heure comparables entre familles (une date seule devient minuit)."""
    if valeur is None:
        return timezone.make_aware(datetime.min.replace(year=1970))
    if not isinstance(valeur, datetime):
        valeur = datetime.combine(valeur, datetime.min.time())
    return valeur if timezone.is_aware(valeur) else timezone.make_aware(valeur)


def _filtre_etat(qs, etat):
    """Filtre un queryset d'une famille sur l'état (brouillon, programme, publie)."""
    maintenant = timezone.now()
    a_une_date = any(champ.name == "date_publication" for champ in qs.model._meta.get_fields())
    if etat == "brouillon":
        return qs.filter(publie=False)
    if etat == "programme":
        return qs.filter(publie=True, date_publication__gt=maintenant) if a_une_date else qs.none()
    if etat == "publie":
        qs = qs.filter(publie=True)
        return qs.filter(Q(date_publication__isnull=True) | Q(date_publication__lte=maintenant)) if a_une_date else qs
    return qs


def _filtre_audience(qs, audience):
    """Articles, galeries et vidéos sont publics ; opportunités et ressources se réservent aux membres."""
    if audience not in ("public", "membres"):
        return qs
    if any(champ.name == "reserve_aux_membres" for champ in qs.model._meta.get_fields()):
        return qs.filter(reserve_aux_membres=(audience == "membres"))
    return qs if audience == "public" else qs.none()


# Icône de famille : une seule teinte neutre (la couleur n'apporte rien ici ; l'état est dit en toutes lettres).
COULEURS = {cle: "bg-base-200 text-base-content/70" for cle in ("article", "opportunite", "ressource", "galerie", "video")}


def _resume(texte, mots=12):
    """Début de la description, sans balises, pour l'afficher sous le titre."""
    return Truncator(strip_tags(texte or "")).words(mots)


def _ligne(famille, cle, objet, **extra):
    ligne = {
        "famille": famille, "cle": cle, "objet": objet, "pk": objet.pk,
        "etat": objet.etat, "etat_libelle": objet.etat_libelle,
        "audience": objet.audience, "audience_libelle": objet.audience_libelle,
        "nouveau": False, "resume": "", "une": None, "une_url": None, "voir": None, "voir_externe": False,
        "modifier": None, "supprimer": None,
    }
    ligne.update(extra)
    ligne["couleur"] = COULEURS[cle]
    # La ligne entière ouvre la fiche ; une vidéo n'en a pas (son lien s'ouvre ailleurs) : elle ouvre sa modification.
    ligne["ouvrir"] = ligne["modifier"] if ligne["voir_externe"] else ligne["voir"]
    return ligne


def _articles(filtres):
    qs = Article.objects.all()
    if filtres["q"]:
        qs = qs.filter(titre__icontains=filtres["q"])
    if filtres["type"]:
        qs = qs.filter(type=filtres["type"])
    qs = _filtre_audience(_filtre_etat(qs, filtres["etat"]), filtres["audience"])
    return [
        _ligne("Article", "article", a, titre=a.titre, resume=_resume(a.contenu), sous_type=a.get_type_display(),
               date=a.date_publication, ordre=_aware(a.date_publication),
               detail=f"{a.lectures} lecture{'s' if a.lectures > 1 else ''}", nouveau=a.est_nouveau,
               une=a.a_la_une, une_url=reverse("bo_article_une", args=[a.pk]),
               voir=reverse("bo_article_detail", args=[a.pk]), modifier=reverse("bo_article_edit", args=[a.pk]),
               supprimer=reverse("bo_article_delete", args=[a.pk]))
        for a in qs
    ]


def _opportunites(filtres):
    qs = Opportunity.objects.all()
    if filtres["q"]:
        qs = qs.filter(titre__icontains=filtres["q"])
    if filtres["type"]:
        qs = qs.filter(type=filtres["type"])
    qs = _filtre_audience(_filtre_etat(qs, filtres["etat"]), filtres["audience"])
    lignes = []
    for o in qs:
        if o.date_limite:
            detail = "Expirée le " if o.est_expire else "Limite le "
            detail += o.date_limite.strftime("%d/%m/%Y")
        else:
            detail = "Sans date limite"
        lignes.append(_ligne(
            "Opportunité", "opportunite", o, titre=o.titre, resume=_resume(o.description), sous_type=o.get_type_display(),
            date=o.date_publication or o.cree_le, ordre=_aware(o.date_publication or o.cree_le), detail=detail,
            voir=reverse("bo_opportunity_detail", args=[o.pk]), modifier=reverse("bo_opportunity_edit", args=[o.pk]),
            supprimer=reverse("bo_opportunity_delete", args=[o.pk]),
        ))
    return lignes


def _ressources(filtres):
    qs = Resource.objects.all()
    if filtres["q"]:
        qs = qs.filter(titre__icontains=filtres["q"])
    if filtres["type"]:
        qs = qs.filter(categorie=filtres["type"])
    qs = _filtre_audience(_filtre_etat(qs, filtres["etat"]), filtres["audience"])
    return [
        _ligne("Ressource", "ressource", r, titre=r.titre, resume=_resume(r.description), sous_type=r.get_categorie_display(),
               date=r.date_publication or r.cree_le, ordre=_aware(r.date_publication or r.cree_le),
               detail=f"{r.telechargements} téléchargement{'s' if r.telechargements > 1 else ''}", nouveau=r.est_nouveau,
               voir=reverse("bo_ressource_detail", args=[r.pk]), modifier=reverse("bo_ressource_edit", args=[r.pk]),
               supprimer=reverse("bo_ressource_delete", args=[r.pk]))
        for r in qs
    ]


def _galeries(filtres):
    qs = Gallery.objects.annotate(
        nb_photos=Count("photos", filter=Q(photos__supprime_le__isnull=True), distinct=True),
        nb_videos=Count("videos", filter=Q(videos__supprime_le__isnull=True), distinct=True),
    )
    if filtres["q"]:
        qs = qs.filter(title__icontains=filtres["q"])
    qs = _filtre_audience(_filtre_etat(qs, filtres["etat"]), filtres["audience"])
    lignes = []
    for g in qs:
        elements = [f"{g.nb_photos} photo{'s' if g.nb_photos > 1 else ''}"]
        if g.nb_videos:
            elements.append(f"{g.nb_videos} vidéo{'s' if g.nb_videos > 1 else ''}")
        lignes.append(_ligne(
            "Galerie", "galerie", g, titre=g.title, resume=_resume(g.description), sous_type="Album photo", date=g.created_at,
            ordre=_aware(g.created_at), detail=", ".join(elements), une=g.is_featured,
            une_url=reverse("bo_gallery_une", args=[g.pk]),
            voir=reverse("gallery_detail", args=[g.pk]), modifier=reverse("gallery_update", args=[g.pk]),
            supprimer=reverse("gallery_delete", args=[g.pk]),
        ))
    return lignes


def _videos(filtres):
    qs = Video.objects.select_related("gallery")
    if filtres["q"]:
        qs = qs.filter(titre__icontains=filtres["q"])
    qs = _filtre_audience(_filtre_etat(qs, filtres["etat"]), filtres["audience"])
    lignes = []
    for v in qs:
        if v.en_traitement:
            detail = "Conversion en cours"
        elif v.statut_traitement == Video.ECHEC:
            detail = "Conversion échouée"
        elif v.est_fichier:
            detail = "Fichier"
        else:
            detail = (v.infos or {}).get("fournisseur", "lien").capitalize()
        if v.gallery_id:
            detail += f" · {v.gallery}"
        voir = v.fichier.url if v.est_fichier else (v.lien or None)
        lignes.append(_ligne(
            "Vidéo", "video", v, titre=v.libelle, resume=_resume(v.description), sous_type="Vidéo", date=v.ajoute_le, ordre=_aware(v.ajoute_le),
            detail=detail, nouveau=v.est_nouveau, une=v.a_la_une, une_url=reverse("bo_video_une", args=[v.pk]),
            voir=voir, voir_externe=True, modifier=reverse("bo_video_edit", args=[v.pk]),
            supprimer=reverse("bo_video_delete", args=[v.pk]),
        ))
    return lignes


CONSTRUCTEURS = {
    "articles": _articles, "opportunites": _opportunites, "ressources": _ressources,
    "galeries": _galeries, "videos": _videos,
}
TYPES_PAR_FAMILLE = {
    "articles": Article.TYPE_CHOICES, "opportunites": Opportunity.TYPE_CHOICES, "ressources": Resource.CATEGORIE_CHOICES,
}


def _compteurs():
    """Total par famille et nombre de brouillons / programmés, pour les onglets et les raccourcis de filtre."""
    maintenant = timezone.now()
    familles = {"articles": Article, "opportunites": Opportunity, "ressources": Resource, "galeries": Gallery, "videos": Video}
    totaux = {cle: modele.objects.count() for cle, modele in familles.items()}
    brouillons = sum(modele.objects.filter(publie=False).count() for modele in familles.values())
    programmes = sum(
        modele.objects.filter(publie=True, date_publication__gt=maintenant).count()
        for modele in (Article, Opportunity, Resource)
    )
    return totaux, brouillons, programmes


@area_required("bureau")
def contenus(request, famille="tout"):
    q = (request.GET.get("q") or "").strip()
    etat = request.GET.get("etat") or ""
    audience = request.GET.get("audience") or ""
    type_actif = request.GET.get("type") or ""
    if etat not in dict(ETATS):
        etat = ""
    if audience not in dict(AUDIENCES):
        audience = ""
    if famille not in CONSTRUCTEURS and famille != "tout":
        famille = "tout"
    choix_type = TYPES_PAR_FAMILLE.get(famille, ())
    if type_actif not in dict(choix_type):
        type_actif = ""

    filtres = {"q": q, "etat": etat, "audience": audience, "type": type_actif}
    cles = list(CONSTRUCTEURS) if famille == "tout" else [famille]
    lignes = []
    for cle in cles:
        lignes += CONSTRUCTEURS[cle](filtres)
    lignes.sort(key=lambda ligne: ligne["ordre"], reverse=True)

    page = Paginator(lignes, PAR_PAGE).get_page(request.GET.get("page"))
    totaux, brouillons, programmes = _compteurs()
    onglets = [
        {"cle": cle, "libelle": libelle, "url": reverse(url_liste),
         "nombre": sum(totaux.values()) if cle == "tout" else totaux[cle], "actif": cle == famille}
        for cle, libelle, url_liste, _ in ONGLETS
    ]
    parametres = request.GET.copy()
    parametres.pop("page", None)
    return render(request, "backoffice/cms/contenus.html", {
        "famille": famille, "onglets": onglets, "onglet_actif": next(o for o in onglets if o["actif"]),
        "creer_url": reverse(next(nouveau for cle, _, _, nouveau in ONGLETS if cle == famille)) if famille != "tout" else None, "lignes": page, "q": q, "etat": etat, "audience": audience,
        "type_actif": type_actif, "choix_type": choix_type, "etats": ETATS, "audiences": AUDIENCES,
        "nouveau": [(libelle, reverse(url)) for libelle, url in NOUVEAU],
        "total": len(lignes), "totaux": totaux, "brouillons": brouillons, "programmes": programmes,
        "querystring": parametres.urlencode(),
        "filtre_actif": bool(q or etat or audience or type_actif),
    })
