"""Vues des ressources, articles et opportunités réservés."""
"""Vues du portail membre-consultant et contenus réservés."""

from django.contrib.auth.decorators import login_required
from amee.espaces import gabarit_espace
from portals.decorators import portal_access_required
from django.db.models import F, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from cms.models import Article, Opportunity, Resource


@login_required
@portal_access_required("contenus")
def resources_list(request):

    ressources = Resource.objects.visibles().order_by("-cree_le")

    # si ressource réservée → membre actif seulement
    if not getattr(request.user, "membership", None) or not request.user.membership.est_membre_actif:
        ressources = ressources.filter(reserve_aux_membres=False)

    return render(
        request,
        "membres/resources/list.html",
        {
            "ressources": ressources,
            "base_template": gabarit_espace(request.user),
        },
    )

def _ressource_accessible(request, pk):
    """Ressource visible, ou `None` si elle est réservée aux membres et que la personne n'est pas membre actif."""
    resource = get_object_or_404(Resource.objects.visibles(), pk=pk)
    if resource.reserve_aux_membres:
        membership = getattr(request.user, "membership", None)
        if not membership or not membership.est_membre_actif:
            return None
    return resource


@login_required
@portal_access_required("contenus")
def resource_detail(request, pk):
    resource = _ressource_accessible(request, pk)
    if resource is None:
        return redirect("resources_list")
    return render(request, "membres/resources/detail.html", {
        "ressource": resource, "base_template": gabarit_espace(request.user),
    })


@login_required
@portal_access_required("contenus")
def resource_download(request, pk):

    resource = _ressource_accessible(request, pk)
    if resource is None:
        return redirect("resources_list")

    # incrémentation atomique (important)
    Resource.objects.filter(pk=resource.pk).update(
        telechargements=F("telechargements") + 1
    )

    return FileResponse(
        resource.fichier.open(),
        as_attachment=True,
        filename=resource.fichier.name.split("/")[-1]
    )

@login_required
@portal_access_required("contenus")
def article_list(request):

    articles = Article.objects.visibles().order_by("-date_publication")

    selected_type = request.GET.get("type")

    if selected_type:
        articles = articles.filter(type=selected_type)

    context = {
        "articles": articles,
        "selected_type": selected_type,
        "type_choices": Article.TYPE_CHOICES,
        "base_template": gabarit_espace(request.user),
    }

    return render(
        request,
        "membres/article/list.html",
        context,
    )

@login_required
@portal_access_required("contenus")
def article_detail(request, slug):

    article = get_object_or_404(
        Article.objects.visibles(),
        slug=slug,
    )

    # incrémentation atomique
    Article.objects.filter(pk=article.pk).update(
        lectures=F("lectures") + 1
    )

    # refresh valeur locale
    article.refresh_from_db(fields=["lectures"])

    return render(
        request,
        "membres/article/detail.html",
        {
            "article": article,
            "base_template": gabarit_espace(request.user),
        },
    )

@login_required
@portal_access_required("member")
def opportunities_list(request):

    today = timezone.now().date()

    opportunities = Opportunity.objects.visibles()

    # -----------------------
    # FILTRE STATUT
    # -----------------------
    statut = request.GET.get("statut")

    if statut == "actives":
        opportunities = opportunities.filter(
            Q(date_limite__gte=today) | Q(date_limite__isnull=True)
        )

    elif statut == "expirees":
        opportunities = opportunities.filter(
            date_limite__lt=today
        )

    # -----------------------
    # FILTRE TYPE
    # -----------------------
    selected_type = request.GET.get("type")

    if selected_type:
        opportunities = opportunities.filter(type=selected_type)

    # -----------------------
    # TRI INTELLIGENT
    # -----------------------
    opportunities = opportunities.order_by(
        "date_limite",  
        "-cree_le"
    )

    context = {
        "opportunities": opportunities,
        "selected_type": selected_type,
        "selected_statut": statut,
        "type_choices": Opportunity.TYPE_CHOICES,
        "base_template": gabarit_espace(request.user),
    }

    return render(
        request,
        "membres/opportunities/list.html",
        context,
    )

@login_required
@portal_access_required("member")
def opportunity_detail(request, pk):

    opportunity = get_object_or_404(
        Opportunity.objects.visibles(),
        pk=pk,
    )

    return render(
        request,
        "membres/opportunities/detail.html",
        {
            "opportunity": opportunity,
            "base_template": gabarit_espace(request.user),
        }
    )

