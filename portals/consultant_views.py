"""Vues des invitations et des missions du consultant."""
"""Vues du portail membre-consultant et contenus réservés."""

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.contrib import messages
from django.db.models import Case, IntegerField, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from interactions.models import ContactRequest
from missions.models import MissionApplication
from portals.models import Notification


STATUTS_INVITATION = {"ENVOYE": "Attend votre réponse", "MISSION_CONFIRME": "Acceptée", "MISSION_TERMINEE": "Mission terminée",
                      "REFUSE": "Déclinée", "SANS_SUITE": "Appel clôturé"}


@login_required
@portal_access_required("consultant")
def sollicitations_list(request):
    from portals.listes import choix, pagine, puces

    base = ContactRequest.objects.filter(consultant=request.user, initie_par="POURVOYEUR").select_related(
        "mission", "pourvoyeur__pourvoyeur_profile")
    sollicitations = base
    statut = choix(request, "statut", STATUTS_INVITATION)
    if statut:
        sollicitations = sollicitations.filter(statut=statut)
    organisation = request.GET.get("organisation", "")
    if organisation.isdecimal():
        sollicitations = sollicitations.filter(pourvoyeur_id=organisation)
    tris = [("recent", "Réception la plus récente"), ("ancien", "Réception la plus ancienne")]
    tri = choix(request, "tri", dict(tris), "recent")
    sollicitations = sollicitations.order_by("cree_le" if tri == "ancien" else "-cree_le")

    organisations = sorted({(c.pourvoyeur_id, _nom_organisation(c.pourvoyeur)) for c in base}, key=lambda x: x[1].lower())
    noms = {str(pk): nom for pk, nom in organisations}
    page = pagine(request, sollicitations)
    return render(request, "membres/sollicitations/list.html", {
        "sollicitations": list(page), "page_obj": page, "total": base.count(),
        "a_traiter": base.filter(statut="ENVOYE").count(),
        "statuts": STATUTS_INVITATION, "statut": statut, "organisations": organisations, "tris": tris, "tri": tri,
        "puces": puces(request, [("statut", "Statut", lambda v: STATUTS_INVITATION.get(v)),
                                 ("organisation", "Organisation", lambda v: noms.get(v))]),
        "reinitialiser": request.path,
    })


def _nom_organisation(pourvoyeur):
    profil = getattr(pourvoyeur, "pourvoyeur_profile", None)
    return (profil.nom_entreprise if profil else "") or pourvoyeur.get_full_name() or "Pourvoyeur d'emploi"


@login_required
@portal_access_required("consultant")
def sollicitation_detail(request, pk):

    contact = get_object_or_404(
        ContactRequest.objects.select_related("mission")
        .prefetch_related("mission__documents"),
        pk=pk,
        consultant=request.user
    )

    if request.method == "POST" and contact.statut == "ENVOYE":

        action = request.POST.get("action")

        if action == "accept":
            new_status = "MISSION_CONFIRME"
        elif action == "refuse":
            new_status = "REFUSE"
        else:
            messages.error(request, "Action inconnue.")
            return redirect("sollicitations_list")

        Notification.objects.create(
            user=contact.pourvoyeur,
            type="CONTACT_RESPONSE",
            message=(
                f"Votre invitation à la mission « {contact.mission.titre} » a été acceptée."
                if action == "accept"
                else f"Votre invitation à la mission « {contact.mission.titre} » a été déclinée."
            ),
            url=reverse("pourvoyeur_mission_detail", args=[contact.mission.id])
        )

        from workflow.transitions import transition_status
        transition_status(contact, new_status, actor=request.user, reason="Réponse à l’invitation")

        messages.success(request, "Votre réponse a été enregistrée.")
        if action == "accept":
            return redirect("collaboration_mission_detail", pk=contact.pk)
        return redirect("sollicitations_list")

    return render(
        request,
        "membres/sollicitations/detail.html",
        {"contact": contact}
    )

@login_required
@portal_access_required("consultant")
def consultant_missions(request):

    contacts = (
        ContactRequest.objects
        .filter(
            consultant=request.user,
            statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"]
        )
        .select_related("mission", "pourvoyeur")
    )

    applications = list(
        MissionApplication.objects
        .filter(
            consultant=request.user,
        )
        .select_related("mission", "mission__pourvoyeur")
        .order_by("-cree_le")
    )
    missions_avec_contact = set(
        ContactRequest.objects.filter(
            consultant=request.user,
            mission_id__in={application.mission_id for application in applications},
        ).values_list("mission_id", flat=True)
    )
    # Une candidature suivie d'une invitation ou d'une mission apparaît dans « contacts », pas ici.
    applications = [application for application in applications if application.mission_id not in missions_avec_contact]

    return render(
        request,
        "membres/missions/list.html",
        {
            "contacts": contacts,
            "applications": applications,
        }
    )

@login_required
@portal_access_required("consultant")
def mission_detail(request, pk):

    contact = get_object_or_404(
        ContactRequest.objects.select_related(
            "mission",
            "pourvoyeur"
        ).prefetch_related(
            "mission__documents"
        ),
        pk=pk,
        consultant=request.user
    )

    # sécurité
    if contact.statut not in [
        "MISSION_CONFIRME",
        "MISSION_TERMINEE"
    ]:
        return redirect("consultant_missions")

    return render(
        request,
        "membres/missions/detail.html",
        {
            "contact": contact,
            "mission": contact.mission,
        }
    )

