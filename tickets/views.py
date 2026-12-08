from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from tickets import services
from tickets.forms import ReponseForm, TicketBureauForm, TicketUtilisateurForm
from tickets.models import Ticket

STATUTS = dict(Ticket.STATUT_CHOICES)


def _base_template(user):
    if services.est_bureau(user):
        return "backoffice/base.html"
    if user.role == "POURVOYEUR":
        return "base_pourvoyeur.html"
    return "base_espace.html"


def _acces(user):
    if not (user.is_active and user.is_active_account):
        raise PermissionDenied
    if not (services.est_bureau(user) or user.role in services.ROLES_UTILISATEURS):
        raise PermissionDenied


@login_required
def liste(request):
    _acces(request.user)
    bureau = services.est_bureau(request.user)
    tickets = services.tickets_visibles(request.user).select_related("utilisateur", "assigne_a")

    statut = request.GET.get("statut", "")
    if statut in STATUTS:
        tickets = tickets.filter(statut=statut)
    portee = request.GET.get("portee", "") if bureau else ""
    if portee == "assignes":
        tickets = tickets.filter(assigne_a=request.user)
    elif portee == "non_assignes":
        tickets = tickets.filter(assigne_a__isnull=True)
    elif portee == "internes":
        tickets = tickets.filter(interne=True)

    page = Paginator(tickets, 30).get_page(request.GET.get("page"))
    return render(request, "tickets/liste.html", {
        "base_template": _base_template(request.user), "bureau": bureau, "page": page,
        "statuts": Ticket.STATUT_CHOICES, "statut": statut, "portee": portee,
    })


@login_required
def nouveau(request):
    _acces(request.user)
    bureau = services.est_bureau(request.user)
    formulaire = TicketBureauForm if bureau else TicketUtilisateurForm
    form = formulaire(request.POST or None)

    if request.method == "POST" and form.is_valid():
        donnees = form.cleaned_data
        try:
            if bureau:
                ticket = services.ouvrir_par_bureau(
                    request.user, donnees["sujet"], donnees["categorie"], donnees["texte"],
                    utilisateur=donnees.get("utilisateur"), interne=donnees.get("interne", False),
                    assigne_a=donnees.get("assigne_a"),
                )
            else:
                ticket = services.ouvrir_par_utilisateur(
                    request.user, donnees["sujet"], donnees["categorie"], donnees["texte"]
                )
        except services.TicketImpossible as erreur:
            messages.error(request, str(erreur))
        else:
            messages.success(request, "Ticket ouvert.")
            return redirect("ticket_detail", pk=ticket.pk)

    return render(request, "tickets/nouveau.html", {
        "base_template": _base_template(request.user), "bureau": bureau, "form": form,
    })


@login_required
def detail(request, pk):
    _acces(request.user)
    ticket = get_object_or_404(
        Ticket.objects.select_related("utilisateur", "assigne_a", "ouvert_par"), pk=pk
    )
    if not services.peut_voir(request.user, ticket):
        raise PermissionDenied
    bureau = services.est_bureau(request.user)

    reponse = ReponseForm()
    if request.method == "POST":
        action = request.POST.get("action", "repondre")
        try:
            if action == "repondre":
                reponse = ReponseForm(request.POST)
                if reponse.is_valid():
                    services.repondre(ticket, request.user, reponse.cleaned_data["texte"])
                    messages.success(request, "Réponse envoyée.")
                    return redirect("ticket_detail", pk=pk)
            elif action == "statut":
                services.changer_statut(ticket, request.user, request.POST.get("statut", ""))
                messages.success(request, "Statut mis à jour.")
                return redirect("ticket_detail", pk=pk)
            elif action == "assigner":
                cible = None
                if request.POST.get("assigne_a", "").isdecimal():
                    cible = get_object_or_404(User, pk=int(request.POST["assigne_a"]))
                services.assigner(ticket, request.user, cible)
                messages.success(request, "Assignation enregistrée.")
                return redirect("ticket_detail", pk=pk)
            else:
                messages.error(request, "Action inconnue.")
        except services.TicketImpossible as erreur:
            messages.error(request, str(erreur))

    return render(request, "tickets/detail.html", {
        "base_template": _base_template(request.user), "bureau": bureau, "ticket": ticket,
        "fil": ticket.messages.select_related("auteur"), "reponse": reponse,
        "membres_bureau": services.membres_bureau() if bureau else [],
        "statuts": Ticket.STATUT_CHOICES,
    })
