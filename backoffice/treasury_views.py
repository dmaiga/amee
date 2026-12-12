"""Vues HTTP de trésorerie; les règles comptables restent dans tresorerie.services."""

import uuid
from datetime import timedelta

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Case, IntegerField, Max, Q, Sum, Value, When
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from amee.access import area_required, has_area_access, role_gestion, superadmin_required
from accounts.models import User
from backoffice.forms import CotisationOrganisationForm
from cms.models import Article
from interactions.models import ContactRequest
from memberships.models import Membership
from missions.models import Mission
from organizations.models import Organization
from portals.models import Notification
from quality_control.models import IncidentReview
from roster.models import ConsultantProfile
from courrier.models import EmailEnFile
from tresorerie.forms import ActivationDigitaleForm, DepenseForm, EnrolementPaiementForm, PaiementSimpleForm
from tresorerie.models import Transaction
from tresorerie.services import TresorerieService, supprimer_transaction

def _cle_paiement(request, nom_session):
    """Renvoie la clé d’un formulaire et vérifie qu’elle est bien liée à la session."""
    cle_session = request.session.get(nom_session)
    if request.method == "POST":
        cle_formulaire = request.POST.get("paiement_token", "")
        return cle_formulaire if cle_formulaire and cle_formulaire == cle_session else ""
    if not cle_session:
        cle_session = uuid.uuid4().hex
        request.session[nom_session] = cle_session
    return cle_session


def _consommer_cle_paiement(request, nom_session, cle):
    if request.session.get(nom_session) == cle:
        request.session.pop(nom_session, None)

#-----------------------------
#
#-----------------------------

@area_required("tableau_de_bord")
def dashboard(request):
    now = timezone.now()
    today = timezone.localdate()
    thirty_days_ago = now - timedelta(days=30)

    membres_actifs = Membership.objects.filter(statut="VALIDE", date_expiration__gte=today).count()
    consultants = ConsultantProfile.objects.filter(statut="VALIDE").count()
    adhesions_en_attente = Membership.objects.filter(statut="EN_ATTENTE").count()

    incidents_ouverts = IncidentReview.objects.filter(statut="OUVERT").count()
    incidents_suivi = IncidentReview.objects.filter(statut__in=["ENQUETE", "ANALYSE"]).count()
    incidents_recents = (
        IncidentReview.objects.filter(statut__in=["OUVERT", "ENQUETE", "ANALYSE"])
        .select_related("contact_request__mission")
        .annotate(
            priorite=Case(
                When(statut="OUVERT", then=Value(0)),
                When(statut="ENQUETE", then=Value(1)),
                default=Value(2),
                output_field=IntegerField(),
            )
        )
        .order_by("priorite", "-cree_le")[:5]
    )

    roster_soumis = ConsultantProfile.objects.filter(statut="SOUMIS")
    roster_a_examiner = roster_soumis.filter(
        Q(eligibilite_decision="NON_EVALUEE") | Q(motif_reexamen_eligibilite__gt="")
    ).count()
    roster_conseil = roster_soumis.filter(eligibilite_decision="SOUMIS_CONSEIL").count()
    eligibles = roster_soumis.filter(eligibilite_decision__in=["ELIGIBLE_OPTION1", "ELIGIBLE_OPTION2"])
    roster_tresorerie = eligibles.filter(
        Q(user__id_membre_association__isnull=True)
        | Q(user__membership__isnull=True)
        | ~Q(user__membership__statut="VALIDE")
        | Q(user__membership__date_expiration__isnull=True)
        | Q(user__membership__date_expiration__lt=today)
    ).count()
    roster_a_valider = eligibles.filter(
        user__id_membre_association__isnull=False,
        user__membership__statut="VALIDE",
        user__membership__date_expiration__gte=today,
    ).count()

    # Les agrégats restent visibles au Bureau; l'accès aux lignes financières est restreint.
    solde = TresorerieService.get_solde()
    entrees_mois = Transaction.objects.filter(
        type_transaction="ENTREE",
        statut="VALIDEE",
        date_transaction__gte=thirty_days_ago,
    ).aggregate(Sum('montant'))['montant__sum'] or 0
    missions_ouvertes = Mission.objects.filter(statut="ACTIVE").count()
    total_contacts = ContactRequest.objects.filter(
        statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"]
    ).count()

    communications = Article.objects.visibles().order_by("-date_publication")[:4]
    activite_recente = Notification.objects.filter(user=request.user).order_by("-created_at")[:5]
    peut_voir_finance = role_gestion(request.user) in {"COMPTA", "SUPERADMIN"}

    context = {
        "today": today,
        "membres_actifs": membres_actifs,
        "consultants": consultants,
        "adhesions_en_attente": adhesions_en_attente,
        "incidents_confies": IncidentReview.objects.filter(statut="ENQUETE", enqueteur=request.user).count(),
        "incidents_ouverts": incidents_ouverts,
        "incidents_suivi": incidents_suivi,
        "incidents_recents": incidents_recents,
        "roster_a_examiner": roster_a_examiner,
        "roster_conseil": roster_conseil,
        "roster_tresorerie": roster_tresorerie,
        "roster_a_valider": roster_a_valider,
        "missions_ouvertes": missions_ouvertes,
        "total_contacts": total_contacts,
        "solde": solde,
        "entrees_mois": entrees_mois,
        "communications": communications,
        "activite_recente": activite_recente,
        "peut_voir_finance": peut_voir_finance,
        "courrier_en_echec": (
            EmailEnFile.objects.filter(statut="ECHEC").count()
            if has_area_access(request.user, "parametres") else 0
        ),
    }
    return render(request, "backoffice/dashboard.html", context)

#-----------------------------
#
#-----------------------------

@area_required("tresorerie")
def enrolement_dashboard(request):

    today = timezone.now().date()
    limite = today - timedelta(days=365)

    # =====================================================
    # INDIVIDUS
    # =====================================================

    individus = (
        User.objects
        .filter(id_membre_association__isnull=False)
        .annotate(
            derniere_cotisation=Max(
                "transactions__date_transaction",
                filter=Q(
                    transactions__categorie="COTISATION",
                    transactions__statut="VALIDEE"
                )
            )
        )
    )

    individus_a_jour = individus.filter(
        derniere_cotisation__gte=limite
    )

    individus_relance = individus.filter(
        Q(derniere_cotisation__lt=limite) |
        Q(derniere_cotisation__isnull=True)
    )

    # =====================================================
    # BUREAUX
    # =====================================================

    bureaux = (
        Organization.objects
        .annotate(
            derniere_cotisation=Max(
                "transactions__date_transaction",
                filter=Q(
                    transactions__categorie="COTISATION_ORG",
                    transactions__statut="VALIDEE"
                )
            )
        )
    )

    bureaux_a_jour = bureaux.filter(
        derniere_cotisation__gte=limite
    )

    bureaux_relance = bureaux.filter(
        Q(derniere_cotisation__lt=limite) |
        Q(derniere_cotisation__isnull=True) |
        Q(est_actif=False)
    )

    # =====================================================
    context = {
        # KPI
        "individus_a_jour": individus_a_jour.count(),
        "individus_relance": individus_relance.count(),
        "bureaux_a_jour": bureaux_a_jour.count(),
        "bureaux_relance": bureaux_relance.count(),

        # tables
        "liste_individus_relance": individus_relance[:10],
        "liste_bureaux_relance": bureaux_relance[:10],
    }

    return render(
        request,
        "backoffice/tresorerie/dashboard.html",
        context
    )

@area_required("tresorerie")
def paiement_bureau(request):
    token = _cle_paiement(request, "paiement_bureau_token")
    if request.method == "POST" and not token:
        messages.warning(request, "Ce formulaire a déjà été traité ou a expiré.")
        return redirect("bo_enrolement_dashboard")

    if request.method == "POST":
        form = CotisationOrganisationForm(request.POST)

        if form.is_valid():

            try:
                TresorerieService.cotisation_organisation(
                    user=request.user,
                    organization=form.cleaned_data["organization"],
                    montant=form.cleaned_data["montant"],
                    description=form.cleaned_data["description"],
                    cle_idempotence=token,
                    metadata={
                        "mode_paiement": form.cleaned_data.get("mode_paiement", ""),
                        "reference_externe": form.cleaned_data.get("reference_externe", ""),
                    },
                )
            except ValueError as exc:
                _consommer_cle_paiement(request, "paiement_bureau_token", token)
                messages.error(request, str(exc))
                return redirect("bo_enrolement_dashboard")

            _consommer_cle_paiement(request, "paiement_bureau_token", token)
            messages.success(request, "Cotisation enregistrée.")
            return redirect("bo_enrolement_dashboard")

    else:
        form = CotisationOrganisationForm()

    return render(
        request,
        "backoffice/tresorerie/cotisation_organisation.html",
        {"form": form, "paiement_token": token},
    )


@area_required("tresorerie")
def enroulement_paiement(request):

    if request.method == "GET":
        token = _cle_paiement(request, "paiement_token")

        return render(
            request,
            "backoffice/tresorerie/enroulemnt_form.html",
            {
                "form": EnrolementPaiementForm(),
                "paiement_token": token,
            },
        )

    form = EnrolementPaiementForm(request.POST, request.FILES)
    token = _cle_paiement(request, "paiement_token")

    if not token:
        messages.warning(request, "Ce formulaire a déjà été traité ou a expiré. Vérifiez le dossier avant de recommencer.")
        return redirect("bo_enrolement_dashboard")

    if not form.is_valid():
        return render(
            request,
            "backoffice/tresorerie/enroulemnt_form.html",
            {"form": form, "paiement_token": token}
        )

    data = form.cleaned_data

    lignes = []
    if data["operation"] in {"ADHESION", "FULL"}:
        if not data["montant_adhesion"]:
            form.add_error("montant_adhesion", "Montant requis.")
        else:
            lignes.append({
                "type_transaction": "ENTREE",
                "categorie": "ADHESION",
                "montant": data["montant_adhesion"],
                "email_payeur": data["email"],
                "description": "Adhésion membre",
            })
    if data["operation"] in {"COTISATION", "FULL"}:
        if not data["montant_cotisation"]:
            form.add_error("montant_cotisation", "Montant requis.")
        else:
            lignes.append({
                "type_transaction": "ENTREE",
                "categorie": "COTISATION",
                "montant": data["montant_cotisation"],
                "email_payeur": data["email"],
                "description": "Cotisation annuelle",
            })
    if form.errors:
        return render(request, "backoffice/tresorerie/enroulemnt_form.html", {
            "form": form, "paiement_token": token,
        })

    try:
        with transaction.atomic():
            membre, _ = User.objects.update_or_create(
                email=data["email"],
                defaults={
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "phone": data["phone"],
                    "organization": data["organization"],
                    "role": "MEMBER",
                },
            )
            Membership.objects.update_or_create(
                user=membre,
                defaults={
                    "eligibilite_option": data["eligibilite_option"],
                    "diplome_niveau": data.get("diplome_niveau"),
                    "diplome_intitule": data.get("diplome_intitule"),
                    "annee_diplome": data.get("annee_diplome"),
                    "cv_document": request.FILES.get("cv_document"),
                    "diplome_document": request.FILES.get("diplome_document"),
                },
            )
            for ligne in lignes:
                ligne["membre"] = membre
                ligne["email_payeur"] = membre.email
                if data.get("description"):
                    ligne["description"] = data["description"]
            TresorerieService.enregistrer_operation(
                request.user,
                lignes,
                token,
                metadata={
                    "description": data.get("description", ""),
                    "mode_paiement": data.get("mode_paiement", ""),
                    "reference_externe": data.get("reference_externe", ""),
                },
            )
    except ValueError as exc:
        _consommer_cle_paiement(request, "paiement_token", token)
        messages.error(request, str(exc))
        return redirect("bo_enrolement_dashboard")

    _consommer_cle_paiement(request, "paiement_token", token)
    messages.success(request, "Enrôlement enregistré.")
    return redirect("bo_enrolement_dashboard")

@area_required("tresorerie")
def tresorerie_paiement_simple(request):
    token = _cle_paiement(request, "paiement_simple_token")
    if request.method == "POST" and not token:
        messages.warning(request, "Ce formulaire a déjà été traité ou a expiré.")
        return redirect("bo_enrolement_dashboard")

    if request.method == "POST":
        form = PaiementSimpleForm(request.POST)

        if form.is_valid():
            data = form.cleaned_data

            user = User.objects.filter(email=data["email"]).first()

            if not user:
                messages.error(request, "Membre introuvable.")
                return redirect("bo_paiement_simple")

            # 🔥 Forcer COTISATION
            try:
                TresorerieService.enregistrer_paiement(
                    user=request.user,
                    data={
                        "type_transaction": "ENTREE",
                        "categorie": "COTISATION",
                        "montant": data["montant"],
                        "membre": user,
                        "email_payeur": user.email,
                        "description": data["description"],
                    },
                    cle_idempotence=token,
                    metadata={
                        "mode_paiement": data.get("mode_paiement", ""),
                        "reference_externe": data.get("reference_externe", ""),
                    },
                )
            except ValueError as exc:
                _consommer_cle_paiement(request, "paiement_simple_token", token)
                messages.error(request, str(exc))
                return redirect("bo_paiement_simple")

            _consommer_cle_paiement(request, "paiement_simple_token", token)
            messages.success(request, "Cotisation enregistrée.")
            return redirect("bo_enrolement_dashboard")

    else:
        form = PaiementSimpleForm()

    return render(request,
                  "backoffice/tresorerie/paiement_simple.html",
                  {"form": form, "paiement_token": token})


@area_required("tresorerie")
def tresorerie_activation(request, user_id):
    token = _cle_paiement(request, f"paiement_activation_{user_id}")
    if request.method == "POST" and not token:
        messages.warning(request, "Ce formulaire a déjà été traité ou a expiré.")
        return redirect("bo_enrolement_dashboard")

    user = get_object_or_404(
        User.objects.select_related("membership"),
        pk=user_id
    )

    if request.method == "POST":
        form = ActivationDigitaleForm(request.POST)

        if form.is_valid():
            data = form.cleaned_data

            lignes = [
                {
                    "type_transaction": "ENTREE",
                    "categorie": "ADHESION",
                    "montant": data["montant_adhesion"],
                    "membre": user,
                    "email_payeur": user.email,
                    "description": "Adhésion digitale",
                },
                {
                    "type_transaction": "ENTREE",
                    "categorie": "COTISATION",
                    "montant": data["montant_cotisation"],
                    "membre": user,
                    "email_payeur": user.email,
                    "description": "Cotisation annuelle",
                },
            ]
            try:
                TresorerieService.enregistrer_operation(
                    request.user,
                    lignes,
                    token,
                    metadata={
                        "description": data.get("description", ""),
                        "mode_paiement": data.get("mode_paiement", ""),
                        "reference_externe": data.get("reference_externe", ""),
                    },
                )
            except ValueError as exc:
                _consommer_cle_paiement(request, f"paiement_activation_{user_id}", token)
                messages.error(request, str(exc))
                return redirect("bo_enrolement_dashboard")

            _consommer_cle_paiement(request, f"paiement_activation_{user_id}", token)
            messages.success(request, "Activation effectuée.")
            return redirect("bo_enrolement_dashboard")

    else:
        form = ActivationDigitaleForm()

    return render(
        request,
        "backoffice/tresorerie/activation.html",
        {"form": form, "membre": user, "paiement_token": token}
    )



@area_required("tresorerie")
def tresorerie_depense(request):
    token = _cle_paiement(request, "paiement_depense_token")
    if request.method == "POST" and not token:
        messages.warning(request, "Ce formulaire a déjà été traité ou a expiré.")
        return redirect("bo_transactions")

    form = DepenseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            TresorerieService.enregistrer_paiement(
                user=request.user,
                data={
                    "type_transaction": "SORTIE",
                    "categorie": data["categorie"],
                    "montant": data["montant"],
                    "description": data["description"],
                },
                cle_idempotence=token,
                metadata={
                    "mode_paiement": data.get("mode_paiement", ""),
                    "reference_externe": data.get("reference_externe", ""),
                },
            )
        except ValueError as exc:
            _consommer_cle_paiement(request, "paiement_depense_token", token)
            messages.error(request, str(exc))
            return redirect("bo_depense")

        _consommer_cle_paiement(request, "paiement_depense_token", token)
        messages.success(request, "Dépense enregistrée.")
        return redirect("bo_transactions")
    return render(
        request,
        "backoffice/tresorerie/depense_form.html",
        {"form": form, "paiement_token": token},
    )



@area_required("tresorerie")
def transactions_list(request):

    type_transaction = request.GET.get("type")
    date_debut = request.GET.get("date_debut")
    date_fin = request.GET.get("date_fin")

    transactions = Transaction.objects.select_related(
        "membre",
        "cree_par"
    ).order_by("-cree_le")

    from django.db.models import Sum

    # -------------------------
    # FILTRES
    # -------------------------
    if type_transaction:
        transactions = transactions.filter(type_transaction=type_transaction)

    if date_debut:
        transactions = transactions.filter(date_transaction__gte=parse_date(date_debut))

    if date_fin:
        transactions = transactions.filter(date_transaction__lte=parse_date(date_fin))

    # -------------------------
    # STATS (filtrées aussi 👈)
    # -------------------------
    base_qs = transactions.filter(statut="VALIDEE")

    entrees = base_qs.filter(type_transaction="ENTREE").aggregate(
        total=Sum("montant")
    )["total"] or 0

    sorties = base_qs.filter(type_transaction="SORTIE").aggregate(
        total=Sum("montant")
    )["total"] or 0

    solde = entrees - sorties

    # -------------------------
    # PAGINATION
    # -------------------------
    paginator = Paginator(transactions, 10)  # 10 par page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "transactions": page_obj,
        "page_obj": page_obj,
        "selected_type": type_transaction,
        "date_debut": date_debut,
        "date_fin": date_fin,
        "solde": solde,
        "entrees": entrees,
        "sorties": sorties,
    }

    return render(
        request,
        "backoffice/tresorerie/transactions_list.html",
        context
    )


@area_required("tresorerie")
def transaction_detail(request, transaction_id):

    transaction = get_object_or_404(
        Transaction.objects.select_related(
            "membre",
            "cree_par",
            "operation",
        ),
        pk=transaction_id
    )

    from audit.models import AuditEvent
    audit_events = AuditEvent.objects.none()
    if role_gestion(request.user) == "SUPERADMIN":
        audit_events = AuditEvent.objects.filter(
            domaine="TRESORERIE",
            objet_type="tresorerie.transaction",
            objet_id=str(transaction.pk),
        ).select_related("acteur")

    return render(
        request,
        "backoffice/tresorerie/transaction_detail.html",
        {"transaction": transaction, "audit_events": audit_events}
    )


@superadmin_required
def audit_transactions(request):
    from audit.models import AuditEvent

    evenements = AuditEvent.objects.filter(
        domaine__in=("TRESORERIE", "ADHESION"),
    ).select_related("acteur")
    recherche = request.GET.get("q", "").strip()
    if recherche:
        evenements = evenements.filter(
            Q(objet_id__icontains=recherche)
            | Q(action__icontains=recherche)
            | Q(motif__icontains=recherche)
            | Q(acteur__email__icontains=recherche)
        )
    return render(request, "backoffice/tresorerie/audit.html", {
        "evenements": evenements.order_by("-cree_le", "-pk")[:300],
        "recherche": recherche,
    })

@require_POST
@area_required("tresorerie")
def transaction_supprimer(request, transaction_id):
    motif = request.POST.get("motif", "").strip()
    try:
        evenement = supprimer_transaction(transaction_id, acteur=request.user, motif=motif)
    except Transaction.DoesNotExist:
        messages.error(request, "Cette écriture n’existe plus.")
        return redirect("bo_transactions")
    messages.success(
        request,
        f"Écriture supprimée. La trace d’audit #{evenement.pk} a été conservée. "
        "Si elle portait un abonnement, sa période a été clôturée.",
    )
    return redirect("bo_transactions")
#-----------------------------
#
#-----------------------------

