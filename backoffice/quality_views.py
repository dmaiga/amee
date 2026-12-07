"""Vues du backoffice pour ce domaine."""
"""Vues HTTP du backoffice AMEE."""

from amee.access import area_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from backoffice.forms import AffecterIncidentForm, StatuerIncidentForm
from quality_control.models import Feedback, IncidentReview


@area_required("bureau")
def incidents_list(request):

    incidents = (
        IncidentReview.objects
        .select_related(
            "consultant",
            "enqueteur",
            "contact_request__mission",
            "feedback",
        )
        .order_by("-cree_le")
    )
    statut = request.GET.get("statut", "")
    if statut in dict(IncidentReview.STATUTS):
        incidents = incidents.filter(statut=statut)

    return render(
        request,
        "backoffice/qualites/incidents_list.html",
        {"incidents": incidents, "statuts": IncidentReview.STATUTS, "statut_filtre": statut}
    )

@area_required("bureau")
def feedback_detail(request, feedback_id):

    feedback = get_object_or_404(
        Feedback.objects.select_related(
            "contact_request__mission",
            "contact_request__consultant",
            "pourvoyeur",
            "incident", 
        ),
        pk=feedback_id
    )

    return render(
        request,
        "backoffice/qualites/feedback_detail.html",
        {"feedback": feedback}
    )

@area_required("bureau")
def affecter_incident(request, incident_id):

    incident = get_object_or_404(IncidentReview, pk=incident_id)

    if incident.enqueteur:
        messages.warning(request, "Incident déjà affecté.")
        return redirect(
            "bo_mission_detail",
            mission_id=incident.contact_request.mission.id
        )

    if request.method == "POST":
        form = AffecterIncidentForm(request.POST, instance=incident)

        if form.is_valid():
            incident = form.save(commit=False)
            incident.save(update_fields=["enqueteur"])
            from workflow.transitions import transition_status
            transition_status(incident, "ENQUETE", actor=request.user, reason="Enquêteur affecté")

            messages.success(request, "Incident affecté.")
            return redirect(
                "bo_mission_detail",
                mission_id=incident.contact_request.mission.id
            )
    else:
        form = AffecterIncidentForm(instance=incident)

    return render(
        request,
        "backoffice/qualites/affecter_incident.html",
        {"form": form, "incident": incident},
    )

@area_required("bureau")
def statuer_incident(request, incident_id):

    incident = get_object_or_404(IncidentReview, pk=incident_id)

    # sécurité enquêteur
    if incident.enqueteur != request.user:
        messages.error(request, "Vous n'êtes pas l'enquêteur assigné.")
        return redirect(
            "bo_mission_detail",
            mission_id=incident.contact_request.mission.id
        )

    if request.method == "POST":
        form = StatuerIncidentForm(request.POST, instance=incident)

        if form.is_valid():
            incident = form.save(commit=False)

            decision = form.cleaned_data["decision"]

            incident.decision = decision
            incident.date_cloture = timezone.now()

            if decision != "NON_LIEU":
                incident.creer_signalement(
                    niveau=form.niveau_prevu,
                    commentaire=incident.rapport_enquete,
                    duree_mois=form.cleaned_data.get("duree_mois"),
                )
            else:
                from workflow.transitions import transition_status
                transition_status(incident, "CLOTURE", actor=request.user, reason="Décision sans suite")

            messages.success(request, "Incident clôturé.")
            return redirect(
                "bo_mission_detail",
                mission_id=incident.contact_request.mission.id
            )
    else:
        form = StatuerIncidentForm(instance=incident)

    return render(
        request,
        "backoffice/qualites/enquete_incident.html",
        {
            "incident": incident,
            "form": form,
        },
    )

@area_required("bureau")
def sanctions_list(request):
    from quality_control.models import Signalement

    signalements = Signalement.objects.select_related("consultant", "incident").order_by("-cree_le")
    return render(request, "backoffice/qualites/sanctions_list.html", {
        "signalements": signalements,
        "decisions_conseil": Signalement.DECISIONS_CONSEIL,
        "aujourdhui": timezone.now().date(),
    })

def _date_ou_aujourdhui(valeur):
    from datetime import date

    try:
        return date.fromisoformat(valeur)
    except (TypeError, ValueError):
        return timezone.now().date()

@require_POST
@area_required("bureau")
def sanction_action(request, signalement_id):
    """Actions du Bureau sur une sanction: trace de médiation, levée de suspension, décision du Conseil."""
    from quality_control import sanctions
    from quality_control.models import Signalement

    signalement = get_object_or_404(Signalement, pk=signalement_id)
    action = request.POST.get("action")

    try:
        if action == "mediation":
            sanctions.enregistrer_mediation(
                signalement, _date_ou_aujourdhui(request.POST.get("date")), request.POST.get("commentaire", ""))
            messages.success(request, "Médiation enregistrée.")
        elif action == "lever":
            sanctions.lever_suspension(signalement)
            messages.success(request, "Suspension levée: le consultant est de nouveau visible.")
        elif action == "conseil":
            sanctions.enregistrer_decision_conseil(
                signalement, request.POST.get("decision", ""),
                _date_ou_aujourdhui(request.POST.get("date")), request.POST.get("commentaire", ""))
            messages.success(request, "Décision du Conseil enregistrée.")
        else:
            messages.error(request, "Action inconnue.")
    except ValidationError as erreur:
        for message in erreur.messages:
            messages.error(request, message)

    return redirect("bo_sanctions")

