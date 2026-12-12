"""Vues des missions et contacts du backoffice; anciens imports maintenus."""
"""Vues HTTP du backoffice AMEE."""

from amee.access import area_required
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from interactions.emails import envoyer_demande_feedback
from interactions.models import ContactRequest, DemandeContact
from interactions.services import plafond_demandes_en_attente
from missions.models import Mission
from quality_control.models import IncidentReview

# Un demandeur est signalé au Bureau comme à surveiller à 75 % du plafond de demandes en attente
# (repérer un abus en amont); le plafond lui-même se règle dans les paramètres du site.
PART_ALERTE_PLAFOND_DEMANDES = 0.75


def seuil_alerte_demandes():
    return max(1, int(plafond_demandes_en_attente() * PART_ALERTE_PLAFOND_DEMANDES))


@area_required("bureau")
def demandes_contact_list(request):
    """Suivi Bureau des demandes directes et signalements qualité."""
    demandes = DemandeContact.objects.select_related("demandeur", "destinataire", "mission")
    statut = request.GET.get("statut", "")
    if statut in dict(DemandeContact.STATUT_CHOICES):
        demandes = demandes.filter(statut=statut)
    demandeur = request.GET.get("demandeur", "").strip()
    if demandeur.isdecimal():
        demandes = demandes.filter(demandeur_id=int(demandeur))
    demandes = demandes[:200]
    demandeurs_a_surveiller = (
        DemandeContact.objects.filter(statut="EN_ATTENTE")
        .values("demandeur_id", "demandeur__first_name", "demandeur__last_name", "demandeur__email")
        .annotate(nb_en_attente=Count("id"))
        .filter(nb_en_attente__gte=seuil_alerte_demandes())
        .order_by("-nb_en_attente")
    )
    return render(request, "backoffice/demandes_contact.html", {
        "demandes": demandes,
        "statuts": DemandeContact.STATUT_CHOICES,
        "statut_filtre": statut,
        "demandeur_filtre": demandeur,
        "demandeurs_a_surveiller": demandeurs_a_surveiller,
        "plafond_demandes": plafond_demandes_en_attente(),
        "seuil_alerte": seuil_alerte_demandes(),
    })


@area_required("bureau")
def signalements_list(request):
    """Signalements d'incident déposés par les pourvoyeurs et les consultants (instruits dans le suivi qualité)."""
    incidents = (
        IncidentReview.objects.select_related("contact_request__mission", "cible", "signalement")
        .order_by("-cree_le")
    )
    statut_incident = request.GET.get("statut_incident", "")
    if statut_incident in dict(IncidentReview.STATUTS):
        incidents = incidents.filter(statut=statut_incident)
    incidents = incidents[:200]
    return render(request, "backoffice/qualites/signalements_list.html", {
        "incidents": incidents,
        "statuts_incident": IncidentReview.STATUTS,
        "statut_incident_filtre": statut_incident,
    })

@area_required("bureau")
def missions_list(request):

    # Missions ciblées (via ContactRequest)
    missions_ciblees = (
        Mission.objects
        .filter(contacts__isnull=False)
        .select_related("pourvoyeur")
        .annotate(
            nb_consultants=Count("contacts", distinct=True)
        )
        .distinct()
        .order_by("-cree_le")
    )

    # Missions publiques avec au moins un RETENU
    missions_publiques = (
        Mission.objects
        .filter(applications__statut="RETENU")
        .select_related("pourvoyeur")
        .annotate(
            nb_consultants=Count(
                "applications",
                filter=Q(applications__statut="RETENU"),
                distinct=True
            )
        )
        .distinct()
        .order_by("-cree_le")
    )

    return render(
        request,
        "backoffice/missions/missions_list.html",
        {
            "missions_ciblees": missions_ciblees,
            "missions_publiques": missions_publiques,
        }
    )

@area_required("bureau")
def mission_detail(request, mission_id):

    mission = get_object_or_404(
        Mission.objects.select_related("pourvoyeur"),
        pk=mission_id
    )

    contacts = (
        ContactRequest.objects
        .filter(mission=mission)
        .select_related("consultant", "feedback", "feedback__incident")
        .prefetch_related("incidents__cible")
    )

    # ✅ Mises en relation réelles (confirmées)
    mises_en_relation = contacts.filter(
        statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"]
    )

    # ✅ Applications publiques retenues uniquement
    applications_retenues = (
        mission.applications
        .filter(statut="RETENU")
        .select_related("consultant")
    )

    return render(
        request,
        "backoffice/missions/mission_detail.html",
        {
            "mission": mission,
            "contacts": contacts,
            "applications_retenues": applications_retenues,
            "mises_en_relation_count": mises_en_relation.count(),
        }
    )

@area_required("bureau")
def demander_feedback(request, contact_id):

    contact = get_object_or_404(ContactRequest, pk=contact_id)

    if contact.statut != "MISSION_TERMINEE":
        messages.error(request, "La mission n'est pas terminée.")
        return redirect("bo_mission_detail", mission_id=contact.mission.id)

    if hasattr(contact, "feedback"):
        messages.warning(request, "Feedback déjà reçu.")
        return redirect("bo_mission_detail", mission_id=contact.mission.id)

    # empêche double relance
    if contact.suivi_envoye:
        messages.info(request, "Une demande de feedback a déjà été envoyée.")
        return redirect("bo_mission_detail", mission_id=contact.mission.id)

    if not envoyer_demande_feedback(contact):
        messages.error(request, "La demande n'a pas pu être mise en file d'envoi.")
        return redirect("bo_mission_detail", mission_id=contact.mission.id)

    contact.suivi_envoye = True
    contact.save(update_fields=["suivi_envoye"])

    messages.success(request, "Demande de feedback mise en file d'envoi : elle partira dans la minute.")

    return redirect("bo_mission_detail", mission_id=contact.mission.id)
