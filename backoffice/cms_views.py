"""Vues du backoffice pour ce domaine."""
"""Vues HTTP du backoffice AMEE."""

from amee import uploads
from amee.access import area_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from cms import video_traitement
from cms.forms import VideoForm
from backoffice.forms import ArticleDocumentFormSet, ArticleForm, OpportunityForm, ResourceForm
from cms.models import Article, Gallery, Opportunity, Resource, Video
from portals.models import Notification


@area_required("bureau")
def cms_dashboard(request):

    context = {
        "articles_total": Article.objects.count(),
        "articles_brouillons": Article.objects.filter(publie=False).count(),
        "resources_total": Resource.objects.count(),
        "opportunities_actives":Opportunity.objects.filter(publie=True).count(),
        'galleries_total': Gallery.objects.count(),
        "videos_total": Video.objects.count(),
        "videos": Video.objects.select_related("gallery").order_by("-ajoute_le")[:5],
        
        'galleries': Gallery.objects.all().order_by('-created_at')[:5],
        "articles": Article.objects.order_by("-date_publication")[:5],
        "resources": Resource.objects.order_by("-cree_le")[:5],
        "opportunities": Opportunity.objects.order_by("-cree_le")[:5],
    }

    return render(
        request,
        "backoffice/cms/dashboard.html",
        context
    )

@area_required("bureau")
def articles_list(request):

    statut = request.GET.get("statut") or ""
    type_article = request.GET.get("type") or ""
    search = request.GET.get("q") or ""

    articles = Article.objects.all().order_by("-date_publication")

    if statut == "publie":
        articles = articles.filter(publie=True)

    elif statut == "brouillon":
        articles = articles.filter(publie=False)

    if type_article:
        articles = articles.filter(type=type_article)

    if search.strip():
        articles = articles.filter(titre__icontains=search.strip())

    return render(
        request,
        "backoffice/cms/articles/articles_list.html",
        {
            "articles": articles,
            "selected_statut": statut,
            "selected_type": type_article,
            "search": search,
            "type_choices": Article.TYPE_CHOICES,  
        }
    )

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

    categorie = request.GET.get("categorie") or ""
    acces = request.GET.get("acces") or ""
    search = request.GET.get("q") or ""

    ressources = Resource.objects.all().order_by("-cree_le")

    if categorie:
        ressources = ressources.filter(categorie=categorie)

    if acces == "membres":
        ressources = ressources.filter(reserve_aux_membres=True)

    elif acces == "public":
        ressources = ressources.filter(reserve_aux_membres=False)

    if search.strip():
        ressources = ressources.filter(titre__icontains=search.strip())

    return render(
        request,
        "backoffice/cms/ressources/ressources_list.html",
        {
            "ressources": ressources,
            "categories": Resource.CATEGORIE_CHOICES,
            "selected_categorie": categorie,
            "selected_acces": acces,
            "search": search,
        }
    )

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

        if form.is_valid():
            ressource = form.save(commit=False)

            if not ressource.publie_par:
                ressource.publie_par = request.user

            ressource.save()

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

    return render(
        request,
        "backoffice/cms/ressources/ressource_form.html",
        {
            "form": form,
            "ressource": ressource,
        }
    )

@area_required("bureau")
def opportunities_list(request):

    statut = request.GET.get("statut")
    visibilite = request.GET.get("visibilite")

    opportunities = Opportunity.objects.all().order_by("-cree_le")

    # filtre statut
    if statut == "active":
        opportunities = opportunities.filter(
            Q(date_limite__gte=timezone.now().date()) | Q(date_limite__isnull=True)
        )
    elif statut == "expire":
        opportunities = opportunities.filter(
            date_limite__lt=timezone.now().date()
        )

    # filtre visibilité
    if visibilite == "public":
        opportunities = opportunities.filter(reserve_aux_membres=False)
    elif visibilite == "membre":
        opportunities = opportunities.filter(reserve_aux_membres=True)

    return render(
        request,
        "backoffice/cms/opportunities/opportunities_list.html",
        {
            "opportunities": opportunities,
            "selected_statut": statut,
            "selected_visibilite": visibilite,
        }
    )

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

    statut = request.GET.get("statut", "")
    abonnes = AbonneNewsletter.objects.all()
    if statut in dict(AbonneNewsletter.STATUT_CHOICES):
        abonnes = abonnes.filter(statut=statut)
    recherche = request.GET.get("q", "").strip()
    if recherche:
        abonnes = abonnes.filter(email__icontains=recherche)

    comptes = {c["statut"]: c["n"] for c in AbonneNewsletter.objects.values("statut").annotate(n=Count("id"))}
    return render(request, "backoffice/newsletter/abonnes.html", {
        "abonnes": abonnes[:500],
        "statut": statut,
        "recherche": recherche,
        "statuts": AbonneNewsletter.STATUT_CHOICES,
        "comptes": comptes,
        "editions": EditionNewsletter.objects.all()[:10],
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
        newsletter.desabonner(abonne.jeton)
        messages.success(request, f"{abonne.email} est désabonné.")
    elif action == "supprimer":
        email = abonne.email
        abonne.delete()
        messages.success(request, f"{email} a été supprimé définitivement de la liste.")
    else:
        messages.error(request, "Action inconnue.")
    return redirect("bo_newsletter")

@area_required("bureau")
def newsletter_export(request):
    """Export CSV des abonnés confirmés."""
    import csv

    from django.http import HttpResponse
    from web_public.models import AbonneNewsletter

    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = 'attachment; filename="abonnes-newsletter.csv"'
    reponse.write("\ufeff")  # Excel
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(["email", "langue", "inscrit le", "confirmé le"])
    for a in AbonneNewsletter.objects.filter(statut="CONFIRME").order_by("email"):
        ecrivain.writerow([a.email, a.langue, a.cree_le.date().isoformat(), a.confirme_le.date().isoformat() if a.confirme_le else ""])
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
    recherche = (request.GET.get("q") or "").strip()
    statut = request.GET.get("statut") or ""
    videos = Video.objects.select_related("gallery").order_by("-ajoute_le", "-pk")
    if recherche:
        videos = videos.filter(titre__icontains=recherche)
    if statut == "publie":
        videos = videos.filter(publie=True)
    elif statut == "brouillon":
        videos = videos.filter(publie=False)
    return render(request, "backoffice/cms/videos/videos_list.html", {
        "videos": videos, "search": recherche, "selected_statut": statut,
    })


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


@area_required("bureau")
@require_POST
def video_a_la_une(request, video_id):
    """Met la vidéo à la une, ou la retire, depuis la liste."""
    video = get_object_or_404(Video, pk=video_id)
    video.a_la_une = not video.a_la_une
    video.save(update_fields=["a_la_une"])
    messages.success(request, f"« {video.libelle} » est à la une." if video.a_la_une else f"« {video.libelle} » n'est plus à la une.")
    return redirect(request.POST.get("retour") if (request.POST.get("retour") or "").startswith("/backoffice/") else "bo_videos_list")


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
            elements.append({"cle": cle, "type": libelle, "titre": getattr(objet, champ), "objet": objet})
    elements.sort(key=lambda e: e["objet"].supprime_le, reverse=True)
    return render(request, "backoffice/cms/corbeille.html", {"elements": elements})
