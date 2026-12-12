"""Vues du backoffice pour ce domaine."""
"""Vues HTTP du backoffice AMEE."""

from amee.access import area_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from backoffice.forms import AffecterIncidentForm, StatuerIncidentForm
from quality_control.models import Feedback, IncidentReview, Sanction


@area_required("bureau")
def incidents_list(request):

    incidents = (
        IncidentReview.objects
        .select_related(
            "cible",
            "enqueteur",
            "contact_request__mission",
            "contact_request__pourvoyeur",
            "contact_request__consultant",
            "signalement",
            "feedback",
        )
        .order_by("-cree_le")
    )
    from portals.listes import pagine, puces

    # On vient pour agir : par défaut, seuls les dossiers non clos ; « TOUS » et chaque statut restent accessibles.
    statut = request.GET.get("statut", "ACTIFS")
    total = incidents.count()
    if statut in dict(IncidentReview.STATUTS):
        incidents = incidents.filter(statut=statut)
    elif statut != "TOUS":
        statut = "ACTIFS"
        incidents = incidents.exclude(statut="CLOTURE")
    page = pagine(request, incidents)
    libelles = {"TOUS": "Tous les statuts", **dict(IncidentReview.STATUTS)}

    return render(
        request,
        "backoffice/qualites/incidents_list.html",
        {"incidents": list(page), "page_obj": page, "total": total, "statuts": IncidentReview.STATUTS,
         "statut_filtre": statut,
         "puces": puces(request, [("statut", "Statut", lambda v: libelles.get(v) if v != "ACTIFS" else None)]),
         "reinitialiser": request.path}
    )

@area_required("bureau")
def incident_detail(request, incident_id):
    """Dossier d'un incident: déclaration, parties, instruction, sanction et journal des actions du Bureau."""
    incident = get_object_or_404(
        IncidentReview.objects.select_related(
            "cible", "enqueteur", "signalement__auteur", "feedback",
            "contact_request__mission", "contact_request__pourvoyeur", "contact_request__consultant",
        ).prefetch_related("journal__acteur"),
        pk=incident_id,
    )
    from tickets.services import membres_bureau

    peut_statuer = incident.statut == "ENQUETE" and incident.enqueteur_id == request.user.pk
    return render(request, "backoffice/qualites/incident_detail.html", {
        "incident": incident,
        "enqueteurs": membres_bureau(),
        "form_statuer": StatuerIncidentForm(instance=incident) if peut_statuer else None,
        "sanction": getattr(incident, "sanction", None),
        "peut_affecter": incident.statut == "OUVERT",
        "peut_statuer": incident.statut == "ENQUETE" and incident.enqueteur_id == request.user.pk,
    })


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

def _prevenir_enqueteur(incident, acteur):
    """L'enquêteur est prévenu : notification dans la gestion et e-mail avec le lien du dossier."""
    from django.urls import reverse

    from amee.courrier import envoyer
    from amee.mailing import absolute_url, salutation
    from courrier.models import TypeCourrier
    from portals.models import Notification

    enqueteur = incident.enqueteur
    if enqueteur is None or enqueteur.pk == acteur.pk:
        return
    lien = reverse("bo_incident_detail", args=[incident.pk])
    mission = incident.contact_request.mission.titre
    Notification.objects.create(
        user=enqueteur, type="SIGNALEMENT", url=lien,
        message=f"Un dossier de signalement vous est confié : {mission}",
    )
    envoyer(
        TypeCourrier.INCIDENT_AFFECTE, enqueteur.email,
        "Un dossier de signalement vous est confié - AMEE",
        f"{salutation(enqueteur.first_name)}\n\n{acteur.get_full_name() or acteur.email} vous confie l'examen d'un "
        f"signalement sur la mission « {mission} ». Vous êtes la seule personne à pouvoir statuer.\n\n"
        f"Ouvrir le dossier : {absolute_url(lien)}\n\nL'équipe AMEE",
        utilisateur=enqueteur,
    )


@area_required("bureau")
def affecter_incident(request, incident_id):

    incident = get_object_or_404(IncidentReview, pk=incident_id)

    if incident.enqueteur:
        messages.warning(request, "Incident déjà affecté.")
        return redirect("bo_incident_detail", incident_id=incident.pk)

    if request.method == "POST":
        form = AffecterIncidentForm(request.POST, instance=incident)

        if form.is_valid():
            incident = form.save(commit=False)
            incident.save(update_fields=["enqueteur"])
            from workflow.transitions import transition_status
            transition_status(incident, "ENQUETE", actor=request.user, reason="Enquêteur affecté")
            incident.journaliser(request.user, "AFFECTATION", incident.enqueteur_display)
            _prevenir_enqueteur(incident, request.user)

            messages.success(request, "Enquêteur affecté.")
            return redirect("bo_incident_detail", incident_id=incident.pk)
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
        return redirect("bo_incident_detail", incident_id=incident.pk)

    if request.method == "POST":
        form = StatuerIncidentForm(request.POST, instance=incident)

        if form.is_valid():
            incident = form.save(commit=False)

            decision = form.cleaned_data["decision"]

            incident.decision = decision
            incident.date_cloture = timezone.now()
            incident.save(update_fields=["rapport_enquete", "decision", "date_cloture"])

            if decision != "NON_LIEU":
                incident.creer_sanction(
                    niveau=form.niveau_prevu,
                    commentaire=incident.rapport_enquete,
                    duree_mois=form.cleaned_data.get("duree_mois"),
                    acteur=request.user,
                )
            else:
                from workflow.transitions import transition_status
                transition_status(incident, "CLOTURE", actor=request.user, reason="Décision sans suite")
                incident.journaliser(request.user, "CLOTURE_SANS_SUITE", incident.rapport_enquete[:500])

            messages.success(request, "Incident clôturé.")
            return redirect("bo_incident_detail", incident_id=incident.pk)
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
    sanctions = Sanction.objects.select_related("cible", "incident").order_by("-cree_le")
    return render(request, "backoffice/qualites/sanctions_list.html", {
        "sanctions": sanctions,
        "decisions_conseil": Sanction.DECISIONS_CONSEIL,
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
def sanction_action(request, sanction_id):
    """Actions du Bureau sur une sanction: trace de médiation, levée de suspension, décision du Conseil."""
    from quality_control import sanctions

    sanction = get_object_or_404(Sanction, pk=sanction_id)
    action = request.POST.get("action")

    try:
        if action == "mediation":
            sanctions.enregistrer_mediation(
                sanction, _date_ou_aujourdhui(request.POST.get("date")), request.POST.get("commentaire", ""),
                acteur=request.user)
            messages.success(request, "Médiation enregistrée.")
        elif action == "lever":
            sanctions.lever_suspension(sanction, acteur=request.user)
            messages.success(request, "Suspension levée: le consultant est de nouveau visible.")
        elif action == "conseil":
            sanctions.enregistrer_decision_conseil(
                sanction, request.POST.get("decision", ""),
                _date_ou_aujourdhui(request.POST.get("date")), request.POST.get("commentaire", ""),
                acteur=request.user)
            messages.success(request, "Décision du Conseil enregistrée.")
        else:
            messages.error(request, "Action inconnue.")
    except ValidationError as erreur:
        for message in erreur.messages:
            messages.error(request, message)

    return redirect("bo_sanctions")

