"""Vues des sollicitations et missions du consultant."""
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


@login_required
@portal_access_required("consultant")
def sollicitations_list(request):

    sollicitations = (
        ContactRequest.objects
        .filter(
            consultant=request.user,
            initie_par="POURVOYEUR"
        )
        .select_related("mission", "pourvoyeur")
        .annotate(
            priority=Case(
                When(statut="ENVOYE", then=Value(0)),  # décision requise en premier
                default=Value(1),
                output_field=IntegerField()
            )
        )
        .order_by("priority", "-cree_le")
    )

    return render(
        request,
        "membres/sollicitations/list.html",
        {"sollicitations": sollicitations}
    )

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
                f"Votre invitation pour la mission « {contact.mission.titre} » a été acceptée."
                if action == "accept"
                else f"Votre invitation pour la mission « {contact.mission.titre} » a été déclinée."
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
    contacts_by_mission = {
        contact.mission_id: contact
        for contact in ContactRequest.objects.filter(
            consultant=request.user,
            mission_id__in={application.mission_id for application in applications},
        )
    }
    for application in applications:
        application.contact_request = contacts_by_mission.get(application.mission_id)
    applications = [application for application in applications if not application.contact_request]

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

