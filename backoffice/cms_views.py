"""Vues du backoffice pour ce domaine."""
"""Vues HTTP du backoffice AMEE."""

from amee import uploads
from amee.access import area_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Count, Q
from datetime import timedelta

from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone, translation
from django.utils.html import strip_tags

from accounts.models import User
from cms import video_traitement
from cms.forms import VideoForm
from backoffice.forms import ArticleDocumentFormSet, ArticleForm, OpportunityForm, ResourceDocumentFormSet, ResourceForm
from backoffice.cms_contenus import contenus
from cms.models import Article, Gallery, Opportunity, Resource, Video
from portals.models import Notification


@area_required("bureau")
def cms_dashboard(request):
    return contenus(request, "tout")


@area_required("bureau")
def articles_list(request):
    return contenus(request, "articles")


@area_required("bureau")
def article_detail(request, article_id):

    article = get_object_or_404(Article, pk=article_id)

    return render(
        request,
        "backoffice/cms/articles/article_detail.html",
        {"article": article}
    )

@area_required("bureau")
def article_form(request, article_id=None):

    article = None

    if article_id:
        article = get_object_or_404(Article, pk=article_id)

    if request.method == "POST":
        form = ArticleForm(
            request.POST,
            request.FILES,
            instance=article
        )

        documents = ArticleDocumentFormSet(
            request.POST, request.FILES, instance=article, prefix="documents"
        )

        if form.is_valid() and documents.is_valid():
            article = form.save(commit=False)
    
            # audit : auteur publication
            if not article.publie_par:
                article.publie_par = request.user
    
            article.save()
            documents.instance = article
            documents.save()
            users = User.objects.filter(
                role__in=["MEMBER", "CONSULTANT"]
            )

            for user in users:
                Notification.objects.create(
                    user=user,
                    type="ARTICLES",
                    message=f"Nouveau article publié : {article.titre}",
                    url=reverse("resources_list")
                )


            return redirect("bo_articles_list")

    else:
        form = ArticleForm(instance=article)
        documents = ArticleDocumentFormSet(instance=article, prefix="documents")

    return render(
        request,
        "backoffice/cms/articles/article_form.html",
        {
            "form": form,
            "documents": documents,
            "article": article,
        }
    )

@area_required("bureau")
def ressources_list(request):
    return contenus(request, "ressources")


@area_required("bureau")
def ressource_detail(request, ressource_id):

    ressource = get_object_or_404(Resource, pk=ressource_id)

    return render(
        request,
        "backoffice/cms/ressources/ressource_detail.html",
        {"ressource": ressource}
    )

@area_required("bureau")
def ressource_form(request, ressource_id=None):

    ressource = None

    if ressource_id:
        ressource = get_object_or_404(Resource, pk=ressource_id)

    if request.method == "POST":
        form = ResourceForm(
            request.POST,
            request.FILES,
            instance=ressource
        )
        documents = ResourceDocumentFormSet(request.POST, request.FILES, instance=ressource, prefix="documents")

        if form.is_valid() and documents.is_valid():
            ressource = form.save(commit=False)

            if not ressource.publie_par:
                ressource.publie_par = request.user

            ressource.save()
            documents.instance = ressource
            documents.save()

            # 🔔 NOTIFICATION MEMBRES / CONSULTANTS
            users = User.objects.filter(
                role__in=["MEMBER", "CONSULTANT"]
            )

            for user in users:
                Notification.objects.create(
                    user=user,
                    type="RESOURCE",
                    message=f"Nouvelle ressource publiée : {ressource.titre}",
                    url=reverse("resources_list")
                )

            return redirect("bo_ressources_list")

    else:
        form = ResourceForm(instance=ressource)
        documents = ResourceDocumentFormSet(instance=ressource, prefix="documents")

    return render(
        request,
        "backoffice/cms/ressources/ressource_form.html",
        {
            "form": form,
            "documents": documents,
            "ressource": ressource,
        }
    )

@area_required("bureau")
def opportunities_list(request):
    return contenus(request, "opportunites")


@area_required("bureau")
def opportunity_detail(request, opportunity_id):

    opportunity = get_object_or_404(Opportunity, pk=opportunity_id)

    return render(
        request,
        "backoffice/cms/opportunities/opportunity_detail.html",
        {"opportunity": opportunity}
    )

@area_required("bureau")
def opportunity_form(request, opportunity_id=None):

    opportunity = None

    if opportunity_id:
        opportunity = get_object_or_404(Opportunity, pk=opportunity_id)

    if request.method == "POST":
        form = OpportunityForm(
            request.POST,
            request.FILES,
            instance=opportunity
        )

        if form.is_valid():
            opportunity = form.save(commit=False)

            # ✅ QUI A PUBLIÉ
            if not opportunity.publie_par:
                opportunity.publie_par = request.user

            opportunity.save()
            consultants = User.objects.filter(
                role__in=["CONSULTANT", "MEMBER"]
            )

            for user in consultants:
                Notification.objects.create(
                    user=user,
                    type="OPPORTUNITY",
                    message=f"Nouvelle opportunité publiée : {opportunity.titre}",
                    url=reverse("opportunities_list")
                )
            return redirect("bo_opportunities_list")

    else:
        form = OpportunityForm(instance=opportunity)

    return render(
        request,
        "backoffice/cms/opportunities/opportunity_form.html",
        {
            "form": form,
            "opportunity": opportunity,
        }
    )

@area_required("bureau")
def newsletter_abonnes(request):
    from web_public.models import AbonneNewsletter, EditionNewsletter

    # « Ancienne demande non confirmée » (avant la suppression de la double confirmation) n'est plus affichée :
    # ces adresses n'ont jamais dit oui, elles ne sont ni des abonnés ni des désabonnés ; la purge les retire.
    statuts = [(v, l) for v, l in AbonneNewsletter.STATUT_CHOICES if v != "EN_ATTENTE"]
    statut = request.GET.get("statut", "")
    abonnes = AbonneNewsletter.objects.exclude(statut="EN_ATTENTE").select_related("desabonne_par")
    if statut in dict(statuts):
        abonnes = abonnes.filter(statut=statut)
    recherche = request.GET.get("q", "").strip()
    if recherche:
        abonnes = abonnes.filter(email__icontains=recherche)

    comptes = {c["statut"]: c["n"] for c in AbonneNewsletter.objects.values("statut").annotate(n=Count("id"))}
    return render(request, "backoffice/newsletter/abonnes.html", {
        "abonnes": abonnes[:500],
        "statut": statut,
        "recherche": recherche,
        "statuts": statuts,
        "comptes": comptes,
        "editions": EditionNewsletter.objects.all()[:15],
    })

@require_POST
@area_required("bureau")
def newsletter_abonne_action(request, pk):
    """Désabonnement manuel, ou suppression définitive (droit à l'effacement)."""
    from web_public import newsletter
    from web_public.models import AbonneNewsletter

    abonne = get_object_or_404(AbonneNewsletter, pk=pk)
    action = request.POST.get("action")
    if action == "desabonner":
        newsletter.desabonner(abonne.jeton, par=request.user)
        messages.success(request, f"{abonne.email} est désabonné. Vous pouvez annuler depuis la liste.")
    elif action == "reabonner":
        if newsletter.annuler_desabonnement(abonne):
            messages.success(request, f"Désabonnement annulé : {abonne.email} est de nouveau abonné.")
        else:
            messages.error(request, "Cette personne s'est désabonnée elle-même : elle doit s'inscrire à nouveau.")
    elif action == "supprimer":
        email = abonne.email
        abonne.delete()
        messages.success(request, f"{email} a été supprimé définitivement de la liste.")
    else:
        messages.error(request, "Action inconnue.")
    return redirect("bo_newsletter")

@area_required("bureau")
def newsletter_export(request):
    """Export CSV des abonnés."""
    import csv

    from django.http import HttpResponse
    from web_public.models import AbonneNewsletter

    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = 'attachment; filename="abonnes-newsletter.csv"'
    reponse.write("\ufeff")  # Excel
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(["email", "langue", "inscrit le"])
    for a in AbonneNewsletter.objects.filter(statut="CONFIRME").order_by("email"):
        ecrivain.writerow([a.email, a.langue, a.cree_le.date().isoformat()])
    return reponse


# --- Suppression douce et corbeille ------------------------------------------------

FAMILLES_CORBEILLE = {
    "article": (Article, "Article", "titre", "bo_articles_list"),
    "ressource": (Resource, "Ressource", "titre", "bo_ressources_list"),
    "opportunite": (Opportunity, "Opportunité", "titre", "bo_opportunities_list"),
    "galerie": (Gallery, "Galerie", "title", "gallery_list"),
    "video": (Video, "Vidéo", "libelle", "bo_videos_list"),
}


def _supprimer(request, modele, pk, retour, libelle):
    objet = get_object_or_404(modele, pk=pk)
    objet.supprimer(par=request.user)
    messages.success(request, f"{libelle} placé dans la corbeille. Vous pouvez le restaurer depuis la corbeille.")
    return redirect(retour)


@area_required("bureau")
def videos_list(request):
    return contenus(request, "videos")


@area_required("bureau")
def video_form(request, video_id=None):
    video = get_object_or_404(Video, pk=video_id) if video_id else None
    if request.method == "POST":
        form = VideoForm(request.POST, request.FILES, instance=video)
        if form.is_valid():
            video = form.save(commit=False)
            if not video.ajoute_par_id:
                video.ajoute_par = request.user
            video.save()
            if video.en_traitement:
                video_traitement.declencher_en_arriere_plan()
            messages.success(request, "Vidéo enregistrée." + (" Le fichier est en cours de conversion ; elle sera publiée dès qu'il est prêt." if video.en_traitement else ""))
            return redirect("bo_videos_list")
    else:
        form = VideoForm(instance=video)
    return render(request, "backoffice/cms/videos/video_form.html", {
        "form": form, "video": video, "video_max_mb": uploads.max_mb(uploads.VIDEO),
        "video_conversion": video_traitement.traitement_actif(),
    })


def _basculer_une(request, modele, pk, champ, defaut):
    """Met un contenu à la une, ou le retire, depuis la liste."""
    objet = get_object_or_404(modele, pk=pk)
    setattr(objet, champ, not getattr(objet, champ))
    objet.save(update_fields=[champ])
    titre = getattr(objet, "libelle", None) or getattr(objet, "titre", None) or getattr(objet, "title", "")
    if getattr(objet, champ):
        messages.success(request, f"« {titre} » est à la une.")
    else:
        messages.success(request, f"« {titre} » n'est plus à la une.")
    retour = request.POST.get("retour") or ""
    return redirect(retour if retour.startswith("/backoffice/") else defaut)


@area_required("bureau")
@require_POST
def video_a_la_une(request, video_id):
    return _basculer_une(request, Video, video_id, "a_la_une", "bo_videos_list")


@area_required("bureau")
@require_POST
def article_a_la_une(request, article_id):
    return _basculer_une(request, Article, article_id, "a_la_une", "bo_articles_list")


@area_required("bureau")
@require_POST
def gallery_a_la_une(request, pk):
    return _basculer_une(request, Gallery, pk, "is_featured", "gallery_list")


@area_required("bureau")
@require_POST
def video_relancer(request, video_id):
    """Relance la conversion d'une vidéo en échec ou restée en attente (l'original est conservé)."""
    video = get_object_or_404(Video, pk=video_id, statut_traitement__in=[Video.ECHEC, Video.ATTENTE])
    if video.source:
        video.statut_traitement = Video.ATTENTE
        video.erreur_traitement = ""
        video.save(update_fields=["statut_traitement", "erreur_traitement"])
        video_traitement.declencher_en_arriere_plan()
        messages.success(request, "Conversion relancée.")
    else:
        messages.error(request, "L'original n'est plus disponible : renvoyez le fichier.")
    return redirect("bo_videos_list")


@area_required("bureau")
@require_POST
def video_delete(request, video_id):
    return _supprimer(request, Video, video_id, "bo_videos_list", "La vidéo")


@area_required("bureau")
@require_POST
def article_delete(request, article_id):
    return _supprimer(request, Article, article_id, "bo_articles_list", "L’article")


@area_required("bureau")
@require_POST
def ressource_delete(request, ressource_id):
    return _supprimer(request, Resource, ressource_id, "bo_ressources_list", "La ressource")


@area_required("bureau")
@require_POST
def opportunity_delete(request, opportunity_id):
    return _supprimer(request, Opportunity, opportunity_id, "bo_opportunities_list", "L’opportunité")


def _apercu(request, rendu):
    reponse = rendu()
    reponse["X-Robots-Tag"] = "noindex, nofollow"     # jamais indexé
    return reponse


@area_required("bureau")
def article_apercu(request, article_id):
    """Rendu de l'article tel que le verra le public, publié ou non (sans compter de lecture)."""
    article = get_object_or_404(Article, pk=article_id)
    mots = len(strip_tags(article.contenu).split())

    def rendu():
        with translation.override("fr"):
            return render(request, "web_public/publications/article_detail.html", {
                "article": article, "reading_minutes": max(1, round(mots / 200)),
                "related": Article.objects.visibles().exclude(pk=article.pk).order_by("-date_publication")[:8],
                "page_url": request.build_absolute_uri(), "seo_language": "fr", "seo_og_locale": "fr_ML",
                "apercu": True, "apercu_etat": article.etat_libelle,
                "apercu_retour": reverse("bo_article_edit", args=[article.pk]),
            })
    return _apercu(request, rendu)


@area_required("bureau")
def opportunity_apercu(request, opportunity_id):
    """Rendu de l'opportunité tel que le verra le public (audience « Public » ; les membres voient aussi les détails)."""
    opportunity = get_object_or_404(Opportunity, pk=opportunity_id)
    return _apercu(request, lambda: render(request, "web_public/publications/opportunity_detail.html", {
        "opp": opportunity, "apercu": True, "apercu_etat": opportunity.etat_libelle,
        "apercu_retour": reverse("bo_opportunity_edit", args=[opportunity.pk]),
    }))


@area_required("bureau")
def corbeille(request):
    """Éléments supprimés des quatre familles de contenu, avec restauration."""
    if request.method == "POST":
        famille = FAMILLES_CORBEILLE.get(request.POST.get("famille"))
        if famille:
            objet = get_object_or_404(famille[0].tous.supprimes(), pk=request.POST.get("pk"))
            objet.restaurer()
            messages.success(request, f"« {getattr(objet, famille[2])} » a été restauré.")
        return redirect("bo_corbeille")

    elements = []
    for cle, (modele, libelle, champ, liste) in FAMILLES_CORBEILLE.items():
        for objet in modele.tous.supprimes().select_related("supprime_par"):
            elements.append({"cle": cle, "type": libelle, "titre": getattr(objet, champ), "objet": objet,
                             "definitif_le": objet.supprime_le + timedelta(days=30)})
    elements.sort(key=lambda e: e["objet"].supprime_le, reverse=True)
    return render(request, "backoffice/cms/corbeille.html", {"elements": elements})
