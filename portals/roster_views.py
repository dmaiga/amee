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
from roster.forms import (
    CatalogProposalForm,
    ConsultantApplicationForm,
    ConsultantCertificationFormSet,
    ConsultantDisponibiliteForm,
    ConsultantExperienceFormSet,
)
from roster.models import CatalogProposal, ConsultantCertification, ConsultantExperience, ConsultantProfile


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

    if request.method == "POST" and form.is_valid():
        form.save(request.user)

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
            "profil": profil,
            "reglement_approuve": settings.ROSTER_REGLEMENT_APPROUVE,
        }
    )

@login_required
@portal_access_required("member")
def roster_catalog_proposal(request):
    if not ConsultantProfile.objects.filter(user=request.user).exists():
        messages.info(request, "Commencez votre dossier consultant avant de proposer un terme au référentiel.")
        return redirect("roster_profile")

    form = CatalogProposalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        proposition = form.save(commit=False)
        proposition.propose_par = request.user
        proposition.save()
        messages.success(request, "Votre proposition a été envoyée pour examen par le superadmin.")
        return redirect("roster_catalog_proposal")

    propositions = CatalogProposal.objects.filter(propose_par=request.user).order_by("-cree_le")[:20]
    return render(request, "membres/roster/proposition_catalogue.html", {
        "form": form,
        "propositions": propositions,
    })

@login_required
@portal_access_required("member")
def roster_repetables(request):
    profil = get_object_or_404(ConsultantProfile, user=request.user)
    certifications = profil.certifications_structurees.exclude(statut_declaration="RETIRE")
    experiences = profil.experiences_structurees.exclude(statut_declaration="RETIRE")
    formset_certifications = ConsultantCertificationFormSet(
        request.POST or None,
        request.FILES or None,
        queryset=certifications,
        prefix="certifications",
    )
    formset_experiences = ConsultantExperienceFormSet(
        request.POST or None,
        request.FILES or None,
        queryset=experiences,
        prefix="experiences",
    )

    if request.method == "POST" and formset_certifications.is_valid() and formset_experiences.is_valid():
        from roster.services.profil import sauvegarder_formsets_declarations
        try:
            compte = sauvegarder_formsets_declarations(
                profil,
                request.user,
                (
                    (formset_certifications, ConsultantCertification),
                    (formset_experiences, ConsultantExperience),
                ),
            )
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))
        else:
            if compte:
                messages.success(request, f"{compte} élément(s) enregistré(s). Les éléments modifiés attendent leur revue.")
            else:
                messages.info(request, "Aucun changement à enregistrer.")
            return redirect("roster_repetables")

    return render(request, "membres/roster/repetables.html", {
        "profil": profil,
        "formset_certifications": formset_certifications,
        "formset_experiences": formset_experiences,
        "certifications_retirees": profil.certifications_structurees.filter(statut_declaration="RETIRE"),
        "experiences_retirees": profil.experiences_structurees.filter(statut_declaration="RETIRE"),
    })

