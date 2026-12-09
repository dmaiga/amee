from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from accounts.models import User
from tickets import services
from tickets.forms import ReponseForm, TicketBureauForm, TicketUtilisateurForm
from amee.espaces import acces_gestion, gabarit_espace
from tickets.models import Ticket

STATUTS = dict(Ticket.STATUT_CHOICES)


URLS = {
    False: {"liste": "ticket_liste", "nouveau": "ticket_nouveau", "detail": "ticket_detail"},
    True: {"liste": "bo_tickets_liste", "nouveau": "bo_ticket_nouveau", "detail": "bo_ticket_detail"},
}


def _entrer(request, gestion, detail_pk=None):
    """Contrôle l'accès à l'espace demandé (la gestion ou l'espace personnel).

    Renvoie une redirection quand la personne frappe à la mauvaise porte mais a bien accès à l'autre espace
    (ancien lien, ou personne qui n'a que la gestion); lève un refus sinon.
    """
    user = request.user
    if not (user.is_active and user.is_active_account):
        raise PermissionDenied
    if gestion:
        if not acces_gestion(user):
            raise PermissionDenied
        return None
    if user.role in services.ROLES_ASSISTANCE:
        return None
    if acces_gestion(user):
        return redirect(URLS[True]["detail" if detail_pk else "liste"], *([detail_pk] if detail_pk else []))
    raise PermissionDenied


def _contexte(request, gestion, **extra):
    return {"base_template": gabarit_espace(request.user, gestion), "bureau": gestion, "urls": URLS[gestion], **extra}


@login_required
def liste(request, gestion=False):
    if (retour := _entrer(request, gestion)) is not None:
        return retour
    tickets = services.tickets_visibles(request.user, gestion).select_related("utilisateur", "assigne_a")

    statut = request.GET.get("statut", "")
    if statut in STATUTS:
        tickets = tickets.filter(statut=statut)
    portee = request.GET.get("portee", "") if gestion else ""
    if portee == "assignes":
        tickets = tickets.filter(assigne_a=request.user)
    elif portee == "non_assignes":
        tickets = tickets.filter(assigne_a__isnull=True)
    elif portee == "internes":
        tickets = tickets.filter(interne=True)

    page = Paginator(tickets, 30).get_page(request.GET.get("page"))
    non_lus = set() if gestion else services.ids_non_lus(tickets)
    return render(request, "tickets/liste.html", _contexte(
        request, gestion, page=page, statuts=Ticket.STATUT_CHOICES, statut=statut, portee=portee, non_lus=non_lus,
    ))


@login_required
def nouveau(request, gestion=False):
    if (retour := _entrer(request, gestion)) is not None:
        return retour
    formulaire = TicketBureauForm if gestion else TicketUtilisateurForm
    form = formulaire(request.POST or None)

    if request.method == "POST" and form.is_valid():
        donnees = form.cleaned_data
        try:
            if gestion:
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
            return redirect(URLS[gestion]["detail"], pk=ticket.pk)

    return render(request, "tickets/nouveau.html", _contexte(request, gestion, form=form))


@login_required
def detail(request, pk, gestion=False):
    if (retour := _entrer(request, gestion, detail_pk=pk)) is not None:
        return retour
    ticket = get_object_or_404(
        Ticket.objects.select_related("utilisateur", "assigne_a", "ouvert_par"), pk=pk
    )
    if not services.peut_voir(request.user, ticket, gestion):
        # Un ancien lien du Bureau vers un ticket qui n'est pas le sien mène à l'espace de gestion.
        if not gestion and acces_gestion(request.user):
            return redirect(URLS[True]["detail"], pk=pk)
        raise PermissionDenied
    url_detail = URLS[gestion]["detail"]
    if not gestion and request.method == "GET":
        services.marquer_lu(ticket, request.user)

    reponse = ReponseForm()
    if request.method == "POST":
        action = request.POST.get("action", "repondre")
        try:
            if action == "repondre":
                reponse = ReponseForm(request.POST)
                if reponse.is_valid():
                    services.repondre(ticket, request.user, reponse.cleaned_data["texte"], gestion)
                    messages.success(request, "Réponse envoyée.")
                    return redirect(url_detail, pk=pk)
            elif action == "statut":
                services.changer_statut(ticket, request.user, request.POST.get("statut", ""), gestion)
                messages.success(request, "Statut mis à jour.")
                return redirect(url_detail, pk=pk)
            elif action == "assigner":
                cible = None
                if request.POST.get("assigne_a", "").isdecimal():
                    cible = get_object_or_404(User, pk=int(request.POST["assigne_a"]))
                if not gestion:
                    raise services.TicketImpossible("Seul le Bureau peut assigner un ticket.")
                services.assigner(ticket, request.user, cible)
                messages.success(request, "Assignation enregistrée.")
                return redirect(url_detail, pk=pk)
            else:
                messages.error(request, "Action inconnue.")
        except services.TicketImpossible as erreur:
            messages.error(request, str(erreur))

    return render(request, "tickets/detail.html", _contexte(
        request, gestion, ticket=ticket,
        fil=ticket.messages.select_related("auteur"), reponse=reponse,
        membres_bureau=services.membres_bureau() if gestion else [],
        statuts=Ticket.STATUT_CHOICES,
    ))
