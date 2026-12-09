"""Vues du dossier consultant et de son référentiel."""
"""Vues du portail membre-consultant et contenus réservés."""

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.views.decorators.http import require_POST
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from roster import reglement
from django.db import transaction

from roster.forms import (
    ConsultantApplicationForm,
    ConsultantCertificationLigneFormSet,
    ConsultantCvForm,
    ConsultantDisponibiliteForm,
    ConsultantExperienceFormSet,
)
from roster.models import (
    ConsultantCertification, ConsultantExperience, ConsultantProfile, ProfileDataHistory, _snapshot_instance,
)
from roster.services.profil import sauvegarder_formsets_declarations


@login_required
@portal_access_required("member")
def roster_dashboard(request):

    profil = getattr(request.user, "profil_roster", None)

    from quality_control.sanctions import sanction_active

    context = {
        "profil": profil,
        "statuts_professionnels": ConsultantProfile.STATUT_EMPLOI,
        "sanction": sanction_active(request.user),
        "reglement_a_accepter": bool(profil and profil.reglement_version_acceptee != reglement.VERSION),
        "reglement_approuve": settings.ROSTER_REGLEMENT_APPROUVE,
    }

    return render(
        request,
        "membres/roster/dashboard.html",
        context
    )

@require_POST
@login_required
@portal_access_required("member")
def roster_accepter_reglement(request):
    """Recueille une nouvelle acceptation sans remettre le profil en validation."""
    if not settings.DEBUG and not settings.ROSTER_REGLEMENT_APPROUVE:
        messages.error(request, "Le règlement du roster est en cours de validation.")
        return redirect("roster_dashboard")
    profil = get_object_or_404(ConsultantProfile, user=request.user)
    if request.POST.get("accepte_reglement") != "on":
        messages.error(request, "Cochez la case après avoir lu le règlement.")
        return redirect("roster_dashboard")
    profil.reglement_accepte_le = timezone.now()
    profil.reglement_version_acceptee = reglement.VERSION
    profil.save(update_fields=["reglement_accepte_le", "reglement_version_acceptee"])
    messages.success(request, "Votre acceptation du règlement a été enregistrée.")
    return redirect("roster_dashboard")

@login_required
@portal_access_required("member")
def roster_evaluations(request):
    """Résumé anonymisé des évaluations reçues (à partir de 10 évaluations)."""
    from quality_control.resume import resume_evaluations

    profil = getattr(request.user, "profil_roster", None)
    if not profil or profil.statut != "VALIDE":
        return redirect("roster_dashboard")

    return render(request, "membres/roster/evaluations.html", {"resume": resume_evaluations(request.user)})

@login_required
@portal_access_required("member")
def roster_disponibilite(request):
    """Disponibilité du consultant: changement libre, sans revalidation."""

    profil = getattr(request.user, "profil_roster", None)

    if not profil or profil.statut != "VALIDE" or request.method != "POST":
        return redirect("roster_dashboard")

    form = ConsultantDisponibiliteForm(request.POST, instance=profil)

    if form.is_valid():
        form.save()
        messages.success(request, "Votre disponibilité a été mise à jour.")
    else:
        messages.error(request, "Disponibilité non enregistrée: valeur invalide.")

    return redirect("roster_dashboard")

@login_required
@portal_access_required("member")
def roster_reexamen(request):

    profil = getattr(request.user, "profil_roster", None)

    if not profil or profil.statut != "REFUSE":
        return redirect("portal_dashboard")

    if request.method == "POST":

        motif = request.POST.get("motif")

        profil.demander_reexamen(
            demandeur=request.user,
            motif=motif
        )

        messages.success(
            request,
            "Votre demande de réexamen a été envoyée."
        )

        return redirect("portal_dashboard")

    return render(
        request,
        "membres/roster/reexamen.html",
        {"profil": profil}
    )

@login_required
@portal_access_required("member")
def roster_profile(request):

    profil, _ = ConsultantProfile.objects.get_or_create(
        user=request.user
    )

    if request.method == "POST" and request.POST.get("effacer_ancienne_zone"):
        profil.experience_geographique = ""
        profil.save(update_fields=["experience_geographique"])
        messages.success(request, "L'ancienne saisie de zone géographique a été effacée.")
        return redirect("roster_profile")

    form = ConsultantApplicationForm(
        request.POST or None,
        request.FILES or None,
        instance=profil
    )
    formset_certifications = ConsultantCertificationLigneFormSet(
        request.POST or None,
        request.FILES or None,
        queryset=profil.certifications_structurees.exclude(statut_declaration="RETIRE"),
        prefix="certifications",
    )

    if request.method == "POST" and form.is_valid() and formset_certifications.is_valid():
        try:
            with transaction.atomic():
                form.save(request.user)
                sauvegarder_formsets_declarations(
                    profil, request.user, ((formset_certifications, ConsultantCertification),)
                )
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            if profil.date_validation:
                messages.success(
                    request,
                    "Votre profil a été mis à jour. Le Bureau voit la date de modification; "
                    "votre statut et votre visibilité restent inchangés sauf décision du Bureau."
                )
            else:
                messages.success(
                    request,
                    "Votre dossier a été enregistré."
                )
            return redirect("member_profile")

    return render(
        request,
        "membres/roster/form.html",
        {
            "form": form,
            "formset_certifications": formset_certifications,
            "profil": profil,
            "reglement_approuve": settings.ROSTER_REGLEMENT_APPROUVE,
        }
    )

@login_required
@portal_access_required("member")
def roster_cv(request):
    """Remplace le CV du profil, à tout moment et sans nouvelle validation (le Bureau voit la date)."""
    profil = getattr(request.user, "profil_roster", None)
    if not profil:
        return redirect("roster_dashboard")
    if request.method != "POST":
        return redirect("roster_dashboard")

    form = ConsultantCvForm(request.POST, request.FILES, instance=profil)
    if not form.is_valid():
        messages.error(request, "; ".join(erreur for liste in form.errors.values() for erreur in liste))
        return redirect("roster_dashboard")

    etat_avant = _snapshot_instance(ConsultantProfile.objects.get(pk=profil.pk)) if profil.date_validation else {}
    profil = form.save(commit=False)
    champs = ["cv_public"]
    if profil.date_validation:
        profil.profil_modifie_le = timezone.now()
        profil.profil_modifie_par = request.user
        champs += ["profil_modifie_le", "profil_modifie_par"]
    profil.save(update_fields=champs)
    if profil.date_validation:
        ProfileDataHistory.enregistrer(
            profil, "MODIFICATION_PROFIL", acteur=request.user,
            motif="Le consultant a remplacé son CV. Le statut reste inchangé.", etat_avant=etat_avant,
        )
    messages.success(request, "Votre CV a été remplacé. Aucune nouvelle validation n'est nécessaire.")
    return redirect("roster_dashboard")

@login_required
@portal_access_required("member")
def roster_catalog_proposal(request):
    """Ancienne page « Proposer un terme » : un terme absent se précise désormais avec « Autre » dans la candidature."""
    messages.info(
        request,
        "Pour un terme qui manque à la liste, choisissez « Autre » dans le formulaire : "
        "l'équipe de gestion lit ces mentions et complète la liste.",
    )
    return redirect("roster_profile")

@login_required
@portal_access_required("member")
def roster_repetables(request):
    """Page facultative « Mes expériences » : hors du parcours de candidature, elle n'influe pas sur l'éligibilité.

    Les certifications se déclarent dans la candidature (étape « Mon expertise »).
    """
    profil = get_object_or_404(ConsultantProfile, user=request.user)
    experiences = profil.experiences_structurees.exclude(statut_declaration="RETIRE")
    formset_experiences = ConsultantExperienceFormSet(
        request.POST or None,
        request.FILES or None,
        queryset=experiences,
        prefix="experiences",
    )

    if request.method == "POST" and formset_experiences.is_valid():
        try:
            compte = sauvegarder_formsets_declarations(
                profil,
                request.user,
                ((formset_experiences, ConsultantExperience),),
            )
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            if compte:
                messages.success(request, f"{compte} élément(s) enregistré(s).")
            else:
                messages.info(request, "Aucun changement à enregistrer.")
            return redirect("roster_repetables")

    return render(request, "membres/roster/repetables.html", {
        "profil": profil,
        "formset_experiences": formset_experiences,
        "experiences_retirees": profil.experiences_structurees.filter(statut_declaration="RETIRE"),
    })
