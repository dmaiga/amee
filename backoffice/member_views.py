"""Vues backoffice pour les membres, pourvoyeurs et profils du roster."""

from collections import defaultdict

from audit.services import enregistrer_evenement

from django.contrib import messages
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Avg, Case, Count, IntegerField, Q, Value, When
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from amee.access import area_required
from amee.mailing import salutation, send_password_setup_email, set_unknown_password
from accounts.models import User
from backoffice.permissions.roster import can_manage_roster
from memberships.models import Membership
from portals.models import PourvoyeurProfile
from roster import referentiel
from roster.forms import DecisionEligibiliteForm
from roster.models import (
    ConsultantCertification,
    ConsultantExperience,
    ConsultantExpertise,
    ConsultantLangue,
    ConsultantProfile,
    ConsultantSecteur,
    ConsultantZoneGeographique,
    ProfileDataHistory,
    RosterDecisionHistory,
)


@area_required("membres")
def membres_list(request):

    from django.db.models import Q
    from portals.listes import pagine, puces

    statut = request.GET.get("statut", "")
    if statut not in dict(Membership.STATUT):
        statut = ""
    q = request.GET.get("q", "").strip()

    dossiers = (
        Membership.objects
        .select_related("user", "user__organization")
        .exclude(user__role="SUPERADMIN")
        .order_by("-cree_le")
    )
    total = dossiers.count()

    if statut:
        dossiers = dossiers.filter(statut=statut)
    if q:
        dossiers = dossiers.filter(
            Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(user__email__icontains=q)
            | Q(user__id_membre_association__icontains=q)
        )
    page = pagine(request, dossiers)

    context = {
        "dossiers": list(page),
        "page_obj": page,
        "total": total,
        "selected_statut": statut,
        "statuts": Membership.STATUT,
        "puces": puces(request, [("q", "Recherche", None), ("statut", "Statut", lambda v: dict(Membership.STATUT).get(v))]),
        "reinitialiser": request.path,
    }

    return render(
        request,
        "backoffice/membres/membres_list.html",
        context
    )

@area_required("membres")
def membre_detail(request, user_id):

    user = get_object_or_404(
        User.objects.select_related(
            "membership",
            "profil_roster"
        ),
        pk=user_id
    )

    membership = getattr(user, "membership", None)

    derniere_transaction = (
        user.transactions
        .filter(statut="VALIDEE")
        .order_by("-date_transaction")
        .first()
    )

    # ===============================
    # ACTIONS DOSSIER
    # ===============================
    if request.method == "POST" and membership:

        action = request.POST.get("action")

        # ❌ REFUSER
        if action == "refuser":

            motif = (request.POST.get("motif") or "").strip()
            if not motif:
                messages.error(request, "Indiquez le motif du refus.")
                return redirect("bo_membre_detail", user_id=user.id)
            from workflow.transitions import transition_status
            transition_status(membership, "REFUSE", actor=request.user, reason="Adhésion refusée")
            membership.valide_par = request.user
            membership.motif_refus = motif
            membership.save()

            messages.success(request, "Candidature refusée.")
            return redirect("bo_membre_detail", user_id=user.id)

        # ✅ ACCEPTER → direction trésorerie
        elif action == "accepter":
            return redirect("bo_activation", user_id=user.id)

    context = {
        "membre": user,
        "membership": membership,
        "periodes_adhesion": membership.periodes.all() if membership else [],
        "derniere_transaction": derniere_transaction,
        "roster_profile": getattr(user, "profil_roster", None),
    }

    return render(
        request,
        "backoffice/membres/membre_detail.html",
        context
    )

@require_POST
@area_required("membres")
def renvoyer_acces_membre(request, user_id):
    membre = get_object_or_404(User.objects.select_related("membership"), pk=user_id)
    if not hasattr(membre, "membership") or not membre.is_active:
        messages.error(request, "Le compte membre doit être actif avant l'envoi d'un accès.")
    elif send_password_setup_email(
        membre,
        subject="Accès à votre espace membre - AMEE",
        intro=f"{salutation(membre.first_name)}\n\nVoici un nouveau lien pour définir votre mot de passe.",
    ):
        messages.success(request, "Un nouveau lien d'accès a été envoyé.")
    else:
        messages.error(request, "L'envoi du lien d'accès a échoué. Réessayez après vérification de la messagerie.")
    return redirect("bo_membre_detail", user_id=user_id)


@area_required("bureau")
def pourvoyeurs_list(request):

    from portals.listes import pagine, puces

    statuts = {"en_attente": "En attente", "verifies": "Vérifiés"}
    statut = request.GET.get("statut", "")
    if statut not in statuts:
        statut = ""
    q = request.GET.get("q", "").strip()

    base = PourvoyeurProfile.objects.select_related("user")
    pourvoyeurs = base
    if statut == "en_attente":
        pourvoyeurs = pourvoyeurs.filter(est_verifie=False)
    elif statut == "verifies":
        pourvoyeurs = pourvoyeurs.filter(est_verifie=True)
    if q:
        pourvoyeurs = pourvoyeurs.filter(
            Q(nom_entreprise__icontains=q) | Q(nom_contact__icontains=q) | Q(email_pro__icontains=q))
    page = pagine(request, pourvoyeurs.order_by("-cree_le"))

    return render(
        request,
        "backoffice/pourvoyeurs/pourvoyeurs_list.html",
        {
            "pourvoyeurs": list(page), "page_obj": page, "total": base.count(),
            "selected_statut": statut, "statuts": statuts,
            "puces": puces(request, [("q", "Recherche", None), ("statut", "Statut", lambda v: statuts.get(v))]),
            "reinitialiser": request.path,
        }
    )


@area_required("bureau")
def pourvoyeur_detail(request, pk):

    pourvoyeur = get_object_or_404(
        PourvoyeurProfile.objects.select_related("user"),
        pk=pk
    )

    user = pourvoyeur.user
    contacts = user.demandes_pourvoyeurs

    # -------------------------
    # MISSIONS
    # -------------------------
    missions_stats = user.missions.aggregate(
        total=Count("id"),
        actives=Count("id", filter=Q(statut="ACTIVE")),
        terminees=Count("id", filter=Q(statut="TERMINEE")),
    )

    # -------------------------
    # COLLABORATIONS REELLES
    # consultants uniques
    # -------------------------
    collaboration_stats = contacts.filter(
        statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"]
    ).aggregate(
        consultants_uniques=Count("consultant", distinct=True),
        collaborations=Count("id"),
        missions_terminees=Count(
            "id",
            filter=Q(statut="MISSION_TERMINEE")
        ),
    )

    # -------------------------
    # FEEDBACK DONNE PAR LE POURVOYEUR
    # -------------------------
    feedback_stats = contacts.filter(
        feedback__isnull=False
    ).aggregate(
        total_feedback=Count("feedback"),
        note_moyenne=Avg("feedback__note"),
    )
    # Signalements déposés par ce pourvoyeur (y compris ceux repris de l'ancienne case « incident »).
    feedback_stats["incidents"] = user.signalements_faits.count()

    # -------------------------
    # STATUT POURVOYEUR SIMPLE
    # -------------------------
    if collaboration_stats["consultants_uniques"] == 0:
        statut_pourvoyeur = "INACTIF"
    elif collaboration_stats["consultants_uniques"] < 3:
        statut_pourvoyeur = "EN_DEMARRAGE"
    else:
        statut_pourvoyeur = "ACTIF"

    return render(
        request,
        "backoffice/pourvoyeurs/pourvoyeur_detail.html",
        {
            "pourvoyeur": pourvoyeur,
            "missions_stats": missions_stats,
            "collaboration_stats": collaboration_stats,
            "feedback_stats": feedback_stats,
            "statut_pourvoyeur": statut_pourvoyeur,
        }
    )


@area_required("bureau")
@transaction.atomic
def valider_pourvoyeur(request, pk):

    pourvoyeur = get_object_or_404(PourvoyeurProfile, pk=pk)

    if pourvoyeur.est_verifie:
        messages.info(request, "Pourvoyeur d'emploi déjà validé.")
        return redirect("pourvoyeur_detail", pk=pk)

    # -----------------------------
    # Activation du compte
    # -----------------------------
    user = pourvoyeur.user
    set_unknown_password(user)
    user.is_active = True
    user.save()

    # -----------------------------
    # Validation profil
    # -----------------------------
    pourvoyeur.est_verifie = True
    from workflow.transitions import transition_status
    transition_status(
        pourvoyeur,
        "VALIDE",
        actor=request.user,
        reason="Pourvoyeur validé par le Bureau",
        field_name="statut_onboarding",
    )
    pourvoyeur.valide_par = request.user
    pourvoyeur.save()

    # -----------------------------
    # EMAIL ACCÈS (lien de définition du mot de passe)
    # -----------------------------
    envoye = send_password_setup_email(
        user,
        subject="Activation de votre espace pourvoyeur d'emploi - AMEE",
        intro=(
            f"{salutation(pourvoyeur.nom_contact)}\n\n"
            f"Le Bureau de l'AMEE a validé votre entreprise : votre espace pourvoyeur d'emploi est prêt."
        ),
    )

    if envoye:
        messages.success(request, "Pourvoyeur d'emploi validé et lien d'accès envoyé.")
    else:
        messages.warning(
            request,
            "Pourvoyeur d'emploi validé, mais l'email d'accès n'a pas pu être envoyé. "
            "Il peut utiliser « Mot de passe oublié » sur la page de connexion.",
        )

    return redirect("pourvoyeur_detail", pk=pk)


@require_POST
@area_required("bureau")
def renvoyer_acces_pourvoyeur(request, pk):
    pourvoyeur = get_object_or_404(PourvoyeurProfile.objects.select_related("user"), pk=pk)
    if not pourvoyeur.est_verifie or not pourvoyeur.user.is_active:
        messages.error(request, "Le compte doit être validé avant l'envoi d'un accès.")
    elif send_password_setup_email(
        pourvoyeur.user,
        subject="Accès à votre espace pourvoyeur d'emploi - AMEE",
        intro=f"{salutation(pourvoyeur.nom_contact)}\n\nVoici un nouveau lien pour définir votre mot de passe.",
    ):
        messages.success(request, "Un nouveau lien d'accès a été envoyé.")
    else:
        messages.error(request, "L'envoi du lien d'accès a échoué. Réessayez après vérification de la messagerie.")
    return redirect("pourvoyeur_detail", pk=pk)

@require_POST
@area_required("bureau")
@transaction.atomic
def suspendre_pourvoyeur(request, pk):
    """Suspend un pourvoyeur d'emploi (abus signalé): son accès est coupé; la réactivation le rétablit."""

    pourvoyeur = get_object_or_404(PourvoyeurProfile, pk=pk)
    user = pourvoyeur.user

    if request.POST.get("action") == "reactiver":
        user.is_active = True
        from workflow.transitions import transition_status
        transition_status(
            pourvoyeur,
            "VALIDE",
            actor=request.user,
            reason="Compte réactivé par le Bureau",
            field_name="statut_onboarding",
        )
        pourvoyeur.est_verifie = True
        messages.success(request, "Pourvoyeur d'emploi réactivé.")
    else:
        motif = (request.POST.get("motif") or "").strip()
        user.is_active = False
        from workflow.transitions import transition_status
        transition_status(
            pourvoyeur,
            "SUSPENDU",
            actor=request.user,
            reason=f"Compte suspendu par le Bureau : {motif}" if motif else "Compte suspendu par le Bureau",
            field_name="statut_onboarding",
        )
        pourvoyeur.est_verifie = False
        messages.warning(request, "Pourvoyeur d'emploi suspendu: il ne peut plus se connecter.")

    user.save(update_fields=["is_active"])
    pourvoyeur.save(update_fields=["est_verifie"])
    return redirect("pourvoyeur_detail", pk=pk)


@area_required("bureau")
@transaction.atomic
def refuser_pourvoyeur(request, pk):

    pourvoyeur = get_object_or_404(PourvoyeurProfile, pk=pk)

    from workflow.transitions import transition_status
    transition_status(
        pourvoyeur,
        "REFUSE",
        actor=request.user,
        reason="Pourvoyeur refusé par le Bureau",
        field_name="statut_onboarding",
    )

    pourvoyeur.user.is_active = False
    pourvoyeur.user.save()

    messages.warning(request, "Pourvoyeur d'emploi refusé.")

    return redirect("pourvoyeurs_list")

#-----------------------------
#
#-----------------------------



@area_required("bureau")
def roster_list(request):

    from portals.listes import pagine, puces

    statuts_connus = dict(ConsultantProfile._meta.get_field("statut").choices)
    statut = request.GET.get("statut", "")
    if statut not in statuts_connus:
        statut = ""
    q = request.GET.get("q", "").strip()
    domaine = request.GET.get("domaine", "")
    codes_domaines = dict(referentiel.MOTS_CLES)
    if domaine not in codes_domaines:
        domaine = ""

    profils = (
        ConsultantProfile.objects
        .select_related(
            "user",
            "user__membership",
            "profil_modifie_par",
            "user__organization",
        )
    )
    profils = profils.order_by("-profil_modifie_le", "-id")

    total = profils.count()
    if statut:
        profils = profils.filter(statut=statut)
    if q:
        profils = profils.filter(
            Q(user__first_name__icontains=q) | Q(user__last_name__icontains=q) | Q(user__email__icontains=q)
            | Q(user__id_membre_association__icontains=q) | Q(titre_professionnel__icontains=q))

    # priorité visuelle :
    # SOUMIS → VALIDE → REFUSE
    profils = profils.annotate(
        ordre_statut=Case(
            When(statut="SOUMIS", then=Value(0)),
            When(statut="VALIDE", then=Value(1)),
            default=Value(2),
            output_field=IntegerField(),
        )
    ).order_by("ordre_statut", "-profil_modifie_le", "-id")

    if domaine:
        profils = [profil for profil in profils if domaine in (profil.mots_cles or [])]

    page = pagine(request, profils)
    context = {
        "profils": list(page),
        "page_obj": page,
        "total": total,
        "selected_statut": statut,
        "selected_domaine": domaine,
        "domaines": referentiel.MOTS_CLES,
        "statuts": ConsultantProfile._meta.get_field("statut").choices,
        "today": timezone.now().date(),
        "puces": puces(request, [("q", "Recherche", None), ("statut", "Statut", lambda v: statuts_connus.get(v)),
                                 ("domaine", "Domaine", lambda v: codes_domaines.get(v))]),
        "reinitialiser": request.path,
    }

    termes_frequents = defaultdict(set)
    profils_avec_autre = 0
    for profil_catalogue in ConsultantProfile.objects.filter(statut="VALIDE").only(
        "id", "secteurs_autres", "zones_autres"
    ).iterator():
        a_des_valeurs = False
        for type_terme, valeur in (
            ("Secteur", profil_catalogue.secteurs_autres),
            ("Zone", profil_catalogue.zones_autres),
        ):
            for ligne in valeur.splitlines():
                libelle = " ".join(ligne.split())
                if libelle:
                    a_des_valeurs = True
                    termes_frequents[(type_terme, libelle.casefold(), libelle)].add(profil_catalogue.pk)
        profils_avec_autre += int(a_des_valeurs)
    context["profils_avec_autres_catalogues"] = profils_avec_autre
    context["termes_autres_frequents"] = [
        {"type": cle[0], "libelle": cle[2], "nombre_profils": len(ids)}
        for cle, ids in sorted(
            termes_frequents.items(),
            key=lambda entree: (-len(entree[1]), entree[0][0], entree[0][2].casefold()),
        )[:8]
    ]

    return render(
        request,
        "backoffice/roster/roster_list.html",
        context
    )

@area_required("bureau")
def roster_detail(request, profil_id):

    profil = get_object_or_404(
        ConsultantProfile.objects
        .select_related(
            "user",
            "user__membership",
            "profil_modifie_par",
        )
        .prefetch_related("historique"),
        pk=profil_id
    )
    if profil.user.profil_prive:
        enregistrer_evenement(
            domaine="ROSTER", action="consultation_profil_prive", objet=profil, acteur=request.user,
            instantane={"personne": profil.user.email, "id_consultant": profil.id_consultant or ""},
        )

    type_profil = ContentType.objects.get_for_model(ConsultantProfile)
    types_declarations = (
        ConsultantExpertise, ConsultantLangue, ConsultantSecteur,
        ConsultantZoneGeographique, ConsultantCertification, ConsultantExperience,
    )
    objets_par_type = {
        ContentType.objects.get_for_model(modele).pk: list(
            modele.objects.filter(profil=profil).values_list("pk", flat=True)
        )
        for modele in types_declarations
    }
    filtre_historique = Q(content_type=type_profil, object_id=profil.pk)
    for type_id, ids in objets_par_type.items():
        if ids:
            filtre_historique |= Q(content_type_id=type_id, object_id__in=ids)
    modifications_profil = ProfileDataHistory.objects.filter(
        filtre_historique,
        evenement__in=("MODIFICATION_PROFIL", "CREATION_DECLARATION", "MODIFICATION_DECLARATION"),
    )
    if profil.date_validation:
        modifications_profil = modifications_profil.filter(cree_le__gte=profil.date_validation)
    else:
        modifications_profil = modifications_profil.none()
    modifications_profil = modifications_profil.select_related("acteur", "content_type").order_by("-cree_le")[:30]
    for modification in modifications_profil:
        apres = modification.etat_apres or {}
        avant = modification.etat_avant or {}
        cles = [
            cle for cle, valeur in apres.items()
            if cle in avant and avant[cle] != valeur
            and cle not in {"mis_a_jour_le", "profil_modifie_le", "profil_modifie_par"}
        ]
        modification.champs_modifies = [
            str(ConsultantProfile._meta.get_field(cle).verbose_name)
            if cle in {champ.name for champ in ConsultantProfile._meta.concrete_fields}
            else cle
            for cle in cles
        ]
        modification.objet_libelle = modification.content_type.model.replace("consultant", "").replace("_", " ").title()

    return render(
        request,
        "backoffice/roster/roster_detail.html",
        {
            "profil": profil,
            "blocages_paiement": profil.blocages(),
            "evaluation": profil.evaluation_eligibilite,
            "decisions_eligibilite": profil.decisions_eligibilite.select_related("decide_par"),
            "choix_decision": profil.choix_decision_eligibilite,
            "modifications_profil": modifications_profil,
        }
    )


@require_POST
@area_required("bureau")
def roster_eligibilite(request, profil_id):
    """Décision d'éligibilité du Bureau: option 1, option 2, soumis au Conseil ou non éligible."""

    profil = get_object_or_404(ConsultantProfile, pk=profil_id)

    form = DecisionEligibiliteForm(request.POST)
    if not form.is_valid():
        for erreurs in form.errors.values():
            for erreur in erreurs:
                messages.error(request, erreur)
        return redirect("bo_roster_detail", profil_id=profil.id)

    try:
        profil.decider_eligibilite(
            form.cleaned_data["decision"],
            par=request.user,
            commentaire=form.cleaned_data["commentaire"],
            date_decision=form.cleaned_data["date_decision"],
            auteur_decision=form.cleaned_data["auteur_decision"],
        )
    except ValidationError as erreur:
        for message in erreur.messages:
            messages.error(request, message)
    else:
        messages.success(request, "Décision d'éligibilité enregistrée.")

    return redirect("bo_roster_detail", profil_id=profil.id)


@require_POST
@area_required("bureau")
def roster_recommander(request, profil_id):
    """Le Bureau marque (ou retire) « Recommandé par l'AMEE »: décision manuelle, jamais calculée."""

    profil = get_object_or_404(ConsultantProfile, pk=profil_id)

    if profil.statut != "VALIDE":
        messages.error(request, "Seul un consultant validé peut être recommandé.")
    else:
        recommande = request.POST.get("recommande") == "1"
        profil.definir_recommandation(recommande)
        messages.success(
            request,
            "Consultant marqué « Recommandé par l'AMEE »." if recommande else "Recommandation retirée.",
        )

    return redirect("bo_roster_detail", profil_id=profil.id)


@require_POST
@area_required("bureau")
def roster_decision(request, profil_id):

    if not can_manage_roster(request.user):
        return HttpResponseForbidden("Accès refusé")

    profil = get_object_or_404(ConsultantProfile, pk=profil_id)

    action = request.POST.get("action")

    if action == "valider":
        try:
            profil.valider(validateur=request.user)
        except ValidationError as erreur:
            for message in erreur.messages:
                messages.error(request, message)
            return redirect("bo_roster_detail", profil_id=profil.id)

    elif action == "refuser":

        motif = request.POST.get("motif_refus")

        if not motif:
            messages.error(request, "Veuillez préciser le motif du refus.")
            return redirect("bo_roster_detail", profil_id=profil.id)

        profil.refuser(
            validateur=request.user,
            motif=motif
        )

    return redirect("bo_roster_detail", profil_id=profil.id)


@require_POST
@area_required("bureau")
def roster_demander_verification(request, profil_id):
    """Suspend temporairement un profil validé et le remet en vérification à la demande du Bureau."""
    profil = get_object_or_404(ConsultantProfile, pk=profil_id)
    motif = request.POST.get("motif", "").strip()
    if profil.statut != "VALIDE":
        messages.error(request, "Seul un consultant actuellement validé peut être remis en vérification.")
    elif not motif:
        messages.error(request, "Indiquez pourquoi une nouvelle vérification est demandée.")
    else:
        from workflow.transitions import transition_status
        ancien = profil.statut
        transition_status(profil, "SOUMIS", actor=request.user, reason=motif)
        profil.motif_reexamen = motif
        profil.save(update_fields=["motif_reexamen"])
        RosterDecisionHistory.objects.create(
            profil=profil,
            ancien_statut=ancien,
            nouveau_statut="SOUMIS",
            motif=motif,
            decision_par=request.user,
        )
        messages.warning(request, "La visibilité du profil est suspendue; il est remis en vérification.")
    return redirect("bo_roster_detail", profil_id=profil.pk)


#-----------------------------
#
#-----------------------------


