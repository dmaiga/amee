#backoffice/web_views.py
from urllib import request
from collections import defaultdict
from django import forms
from django.shortcuts import render, redirect,get_object_or_404
from django.contrib.auth import authenticate, login
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden
from django.contrib.auth.decorators import login_required
from amee.access import area_required, superadmin_required
from amee.mailing import send_password_setup_email, set_unknown_password
from django.utils import timezone
from datetime import timedelta
from django.urls import reverse   
from django.db.models import Prefetch,Sum,Count, Q,Max,Avg
from django.db.models import Case, When, Value, IntegerField
from django.utils import timezone

from django.utils import timezone
from django.core.mail import send_mail
from django.contrib import messages




from backoffice.permissions.roster import can_manage_roster

from accounts.models import User
from web_public.models import ParametresAssociation
from roster.models import (
    ConsultantProfile, ConsultantCertification, ConsultantExperience, ConsultantExpertise,
    ConsultantLangue, ConsultantSecteur, ConsultantZoneGeographique,
    ProfileDataHistory, RosterDecisionHistory,
)
from django.contrib.contenttypes.models import ContentType
from roster.forms import DecisionEligibiliteForm
from missions.models import Mission,MissionApplication
from interactions.models import ContactRequest, DemandeContact


@area_required("bureau")
def demandes_contact_list(request):
    """Suivi Bureau des demandes directes et signalements qualité."""
    demandes = DemandeContact.objects.select_related("pourvoyeur", "consultant", "mission")
    statut = request.GET.get("statut", "")
    if statut in dict(DemandeContact.STATUT_CHOICES):
        demandes = demandes.filter(statut=statut)
    pourvoyeur = request.GET.get("pourvoyeur", "").strip()
    if pourvoyeur.isdecimal():
        demandes = demandes.filter(pourvoyeur_id=int(pourvoyeur))
    demandes = demandes[:200]
    incidents = (
        IncidentReview.objects.select_related("contact_request__mission", "consultant", "feedback")
        .order_by("-cree_le")
    )
    statut_incident = request.GET.get("statut_incident", "")
    if statut_incident in dict(IncidentReview.STATUTS):
        incidents = incidents.filter(statut=statut_incident)
    incidents = incidents[:200]
    return render(request, "backoffice/demandes_contact.html", {
        "demandes": demandes,
        "statuts": DemandeContact.STATUT_CHOICES,
        "statut_filtre": statut,
        "pourvoyeur_filtre": pourvoyeur,
        "incidents": incidents,
        "statuts_incident": IncidentReview.STATUTS,
        "statut_incident_filtre": statut_incident,
    })
from cms.models import Article, Resource, Opportunity

from quality_control.models import Feedback,IncidentReview


from tresorerie.models import Transaction

from backoffice.forms import (
    ArticleForm,ResourceForm,
    OpportunityForm,AffecterIncidentForm,
    StatuerIncidentForm, EnrolementOrganisationForm,
    PaiementCreationOrganisationForm,CotisationOrganisationForm
    )
from portals.models import Notification
from django.urls import reverse


from memberships.models import Membership
    
from organizations.models import Organization
from memberships.models import Membership

from organizations.models import Organization

from backoffice.forms import DateAffiliationOrganisationForm, OrganizationForm
from roster import referentiel

from datetime import timedelta
from django.utils import timezone

from tresorerie.services import TresorerieService
from tresorerie.services import supprimer_transaction

from django.contrib.auth import logout
from django.contrib.auth import authenticate, login
from django.shortcuts import redirect

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from portals.models import ClientProfile
import secrets
import string

import uuid

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction

from django.contrib.auth import get_user_model
from django.shortcuts import redirect
from django.contrib import messages
from django.core.paginator import Paginator
from django.utils.dateparse import parse_date
from datetime import datetime
from django.db.models import Count, Q
from django.db.models import Count, Q

from django.db.models import Count, Q
from portals.models import Notification
from django.urls import reverse
from accounts.models import User
from django.utils import timezone
from django.db.models import Q
from django.shortcuts import render, redirect, get_object_or_404
from cms.models import Mandat, BoardRole, BoardMembership
from cms.forms import MandatForm, BoardRoleForm, BoardMembershipForm

from django.contrib import messages
from django.core.exceptions import ValidationError

from django.contrib import messages

from tresorerie.forms import EnrolementPaiementForm,PaiementSimpleForm,ActivationDigitaleForm

User = get_user_model()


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

    communications = Article.objects.filter(publie=True).order_by("-date_publication")[:4]
    activite_recente = Notification.objects.filter(user=request.user).order_by("-created_at")[:5]
    peut_voir_finance = request.user.is_superuser or request.user.role in {"COMPTA", "SUPERADMIN"}

    context = {
        "today": today,
        "membres_actifs": membres_actifs,
        "consultants": consultants,
        "adhesions_en_attente": adhesions_en_attente,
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

    membership = user.membership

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

    context = {}

    if request.method == "POST":

        data = {
            "type_transaction": "SORTIE",
            "categorie": request.POST.get("categorie"),
            "montant": int(request.POST.get("montant")),
            "description": request.POST.get("description"),
        }

        try:
            transaction = TresorerieService.enregistrer_paiement(
                user=request.user,
                data=data,
                cle_idempotence=token,
                metadata={
                    "mode_paiement": request.POST.get("mode_paiement", ""),
                    "reference_externe": request.POST.get("reference_externe", ""),
                },
            )
        except ValueError as exc:
            _consommer_cle_paiement(request, "paiement_depense_token", token)
            messages.error(request, str(exc))
            return redirect("bo_depense")

        _consommer_cle_paiement(request, "paiement_depense_token", token)
        context["success"] = f"Dépense #{transaction.id} enregistrée ✅"
        return redirect("bo_transactions")
    return render(
        request,
        "backoffice/tresorerie/depense_form.html",
        {**context, "paiement_token": token}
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
    if request.user.is_superuser or request.user.role == "SUPERADMIN":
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

@area_required("membres")
def membres_list(request):

    statut = request.GET.get("statut")

    dossiers = (
        Membership.objects
        .select_related("user", "user__organization")
        .exclude(user__role="SUPERADMIN")
        .order_by("-cree_le")
    )

    if statut:
        dossiers = dossiers.filter(statut=statut)

    context = {
        "dossiers": dossiers,
        "selected_statut": statut,
        "statuts": Membership.STATUT,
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

            from workflow.transitions import transition_status
            transition_status(membership, "REFUSE", actor=request.user, reason="Adhésion refusée")
            membership.valide_par = request.user
            membership.motif_refus = request.POST.get("motif")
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
        subject="Accès à votre espace membre AMEE",
        intro=f"Bonjour {membre.first_name or ''},\n\nVoici un nouveau lien pour définir votre mot de passe.",
    ):
        messages.success(request, "Un nouveau lien d'accès a été envoyé.")
    else:
        messages.error(request, "L'envoi du lien d'accès a échoué. Réessayez après vérification de la messagerie.")
    return redirect("bo_membre_detail", user_id=user_id)


@area_required("bureau")
def clients_list(request):

    statut = request.GET.get("statut")

    clients = ClientProfile.objects.select_related("user")

    if statut == "en_attente":
        clients = clients.filter(est_verifie=False)

    elif statut == "verifies":
        clients = clients.filter(est_verifie=True)

    clients = clients.order_by("-cree_le")

    return render(
        request,
        "backoffice/clients/clients_list.html",
        {
            "clients": clients,
            "selected_statut": statut,
        }
    )


@area_required("bureau")
def client_detail(request, pk):

    client = get_object_or_404(
        ClientProfile.objects.select_related("user"),
        pk=pk
    )

    user = client.user
    contacts = user.demandes_clients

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
    # FEEDBACK DONNE PAR LE CLIENT
    # -------------------------
    feedback_stats = contacts.filter(
        feedback__isnull=False
    ).aggregate(
        total_feedback=Count("feedback"),
        note_moyenne=Avg("feedback__note"),
        incidents=Count(
            "feedback",
            filter=Q(feedback__incident_signale=True)
        ),
    )

    # -------------------------
    # STATUT CLIENT SIMPLE
    # -------------------------
    if collaboration_stats["consultants_uniques"] == 0:
        statut_client = "INACTIF"
    elif collaboration_stats["consultants_uniques"] < 3:
        statut_client = "EN_DEMARRAGE"
    else:
        statut_client = "ACTIF"

    return render(
        request,
        "backoffice/clients/client_detail.html",
        {
            "client": client,
            "missions_stats": missions_stats,
            "collaboration_stats": collaboration_stats,
            "feedback_stats": feedback_stats,
            "statut_client": statut_client,
        }
    )


@area_required("bureau")
@transaction.atomic
def valider_client(request, pk):

    client = get_object_or_404(ClientProfile, pk=pk)

    if client.est_verifie:
        messages.info(request, "Pourvoyeur d'emploi déjà validé.")
        return redirect("client_detail", pk=pk)

    # -----------------------------
    # Activation du compte
    # -----------------------------
    user = client.user
    set_unknown_password(user)
    user.is_active = True
    user.save()

    # -----------------------------
    # Validation profil
    # -----------------------------
    client.est_verifie = True
    from workflow.transitions import transition_status
    transition_status(client, "VALIDE", actor=request.user, reason="Pourvoyeur validé par le Bureau")
    client.valide_par = request.user
    client.save()

    # -----------------------------
    # EMAIL ACCÈS (lien de définition du mot de passe)
    # -----------------------------
    envoye = send_password_setup_email(
        user,
        subject="Activation de votre espace pourvoyeur d'emploi AMEE",
        intro=(
            f"Bonjour {client.nom_contact},\n\n"
            f"Votre entreprise a été validée par notre équipe."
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

    return redirect("client_detail", pk=pk)


@require_POST
@area_required("bureau")
def renvoyer_acces_client(request, pk):
    client = get_object_or_404(ClientProfile.objects.select_related("user"), pk=pk)
    if not client.est_verifie or not client.user.is_active:
        messages.error(request, "Le compte doit être validé avant l'envoi d'un accès.")
    elif send_password_setup_email(
        client.user,
        subject="Accès à votre espace pourvoyeur d'emploi AMEE",
        intro=f"Bonjour {client.nom_contact},\n\nVoici un nouveau lien pour définir votre mot de passe.",
    ):
        messages.success(request, "Un nouveau lien d'accès a été envoyé.")
    else:
        messages.error(request, "L'envoi du lien d'accès a échoué. Réessayez après vérification de la messagerie.")
    return redirect("client_detail", pk=pk)

@require_POST
@area_required("bureau")
@transaction.atomic
def suspendre_client(request, pk):
    """Suspend un pourvoyeur d'emploi (abus signalé): son accès est coupé; la réactivation le rétablit."""

    client = get_object_or_404(ClientProfile, pk=pk)
    user = client.user

    if request.POST.get("action") == "reactiver":
        user.is_active = True
        from workflow.transitions import transition_status
        transition_status(client, "VALIDE", actor=request.user, reason="Compte réactivé par le Bureau")
        client.est_verifie = True
        messages.success(request, "Pourvoyeur d'emploi réactivé.")
    else:
        user.is_active = False
        from workflow.transitions import transition_status
        transition_status(client, "SUSPENDU", actor=request.user, reason="Compte suspendu par le Bureau")
        client.est_verifie = False
        messages.warning(request, "Pourvoyeur d'emploi suspendu: il ne peut plus se connecter.")

    user.save(update_fields=["is_active"])
    client.save(update_fields=["est_verifie"])
    return redirect("client_detail", pk=pk)


@area_required("bureau")
@transaction.atomic
def refuser_client(request, pk):

    client = get_object_or_404(ClientProfile, pk=pk)

    from workflow.transitions import transition_status
    transition_status(client, "REFUSE", actor=request.user, reason="Pourvoyeur refusé par le Bureau")

    client.user.is_active = False
    client.user.save()

    messages.warning(request, "Pourvoyeur d'emploi refusé.")

    return redirect("clients_list")

#-----------------------------
#
#-----------------------------



@area_required("bureau")
def roster_list(request):

    statut = request.GET.get("statut")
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

    if statut:
        profils = profils.filter(statut=statut)

    # 🔥 priorité visuelle :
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

    context = {
        "profils": profils,
        "selected_statut": statut,
        "selected_domaine": domaine,
        "domaines": referentiel.MOTS_CLES,
        "statuts": ConsultantProfile._meta.get_field("statut").choices,
        "today": timezone.now().date(),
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


@area_required("bureau")
def missions_list(request):

    # Missions ciblées (via ContactRequest)
    missions_ciblees = (
        Mission.objects
        .filter(contacts__isnull=False)
        .select_related("client")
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
        .select_related("client")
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
        Mission.objects.select_related("client"),
        pk=mission_id
    )

    contacts = (
        ContactRequest.objects
        .filter(mission=mission)
        .select_related("consultant", "feedback", "feedback__incident")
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
    
    # 🔴 empêche double relance
    if contact.suivi_envoye:
        messages.info(request, "Une demande de feedback a déjà été envoyée.")
        return redirect("bo_mission_detail", mission_id=contact.mission.id)

    # envoi email
    lien = f"/feedback/{contact.id}/"

    send_mail(
        subject="Merci d'évaluer votre mission AMEE",
        message=f"""
Bonjour,

Votre mission est terminée.
Merci de partager votre retour :

{lien}

AMEE – Qualité réseau
""",
        from_email="noreply@amee.org",
        recipient_list=[contact.client.email],
    )

    contact.suivi_envoye = True
    contact.save(update_fields=["suivi_envoye"])

    messages.success(request, "Demande de feedback envoyée.")

    return redirect("bo_mission_detail", mission_id=contact.mission.id)

#-----------------------------
#
#-----------------------------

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
            "client",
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

#-----------------------------
#
#-----------------------------

@area_required("bureau")
def cms_dashboard(request):

    context = {
        "articles_total": Article.objects.count(),
        "articles_brouillons": Article.objects.filter(publie=False).count(),
        "resources_total": Resource.objects.count(),
        "opportunities_actives":Opportunity.objects.filter(publie=True).count(),
        'galleries_total': Gallery.objects.count(),
        
        'galleries': Gallery.objects.all().order_by('-created_at')[:5],
        "articles": Article.objects.order_by("-date_publication")[:5],
        "resources": Resource.objects.order_by("-cree_le")[:5],
        "opportunities": Opportunity.objects.order_by("-cree_le")[:5],
    }

    return render(
        request,
        "backoffice/cms/dashboard.html",
        context
    )

# ----------------------------- 

@area_required("bureau")
def articles_list(request):

    statut = request.GET.get("statut") or ""
    type_article = request.GET.get("type") or ""
    search = request.GET.get("q") or ""

    articles = Article.objects.all().order_by("-date_publication")

    if statut == "publie":
        articles = articles.filter(publie=True)

    elif statut == "brouillon":
        articles = articles.filter(publie=False)

    if type_article:
        articles = articles.filter(type=type_article)

    if search.strip():
        articles = articles.filter(titre__icontains=search.strip())

    return render(
        request,
        "backoffice/cms/articles/articles_list.html",
        {
            "articles": articles,
            "selected_statut": statut,
            "selected_type": type_article,
            "search": search,
            "type_choices": Article.TYPE_CHOICES,  
        }
    )

@area_required("bureau")
def article_detail(request, article_id):

    article = get_object_or_404(Article, pk=article_id)

    return render(
        request,
        "backoffice/cms/articles/article_detail.html",
        {"article": article}
    )

@area_required("bureau")
def article_form(request, article_id=None):

    article = None

    if article_id:
        article = get_object_or_404(Article, pk=article_id)

    if request.method == "POST":
        form = ArticleForm(
            request.POST,
            request.FILES,
            instance=article
        )

        if form.is_valid():
            article = form.save(commit=False)
    
            # audit : auteur publication
            if not article.publie_par:
                article.publie_par = request.user
    
            article.save()
            users = User.objects.filter(
                role__in=["MEMBER", "CONSULTANT"]
            )

            for user in users:
                Notification.objects.create(
                    user=user,
                    type="ARTICLES",
                    message=f"Nouveau article publié : {article.titre}",
                    url=reverse("resources_list")
                )


            return redirect("bo_articles_list")

    else:
        form = ArticleForm(instance=article)

    return render(
        request,
        "backoffice/cms/articles/article_form.html",
        {
            "form": form,
            "article": article,
        }
    )

# -----------------------------

@area_required("bureau")
def ressources_list(request):

    categorie = request.GET.get("categorie") or ""
    acces = request.GET.get("acces") or ""
    search = request.GET.get("q") or ""

    ressources = Resource.objects.all().order_by("-cree_le")

    if categorie:
        ressources = ressources.filter(categorie=categorie)

    if acces == "membres":
        ressources = ressources.filter(reserve_aux_membres=True)

    elif acces == "public":
        ressources = ressources.filter(reserve_aux_membres=False)

    if search.strip():
        ressources = ressources.filter(titre__icontains=search.strip())

    return render(
        request,
        "backoffice/cms/ressources/ressources_list.html",
        {
            "ressources": ressources,
            "categories": Resource.CATEGORIE_CHOICES,
            "selected_categorie": categorie,
            "selected_acces": acces,
            "search": search,
        }
    )

@area_required("bureau")
def ressource_detail(request, ressource_id):

    ressource = get_object_or_404(Resource, pk=ressource_id)

    return render(
        request,
        "backoffice/cms/ressources/ressource_detail.html",
        {"ressource": ressource}
    )


@area_required("bureau")
def ressource_form(request, ressource_id=None):

    ressource = None

    if ressource_id:
        ressource = get_object_or_404(Resource, pk=ressource_id)

    if request.method == "POST":
        form = ResourceForm(
            request.POST,
            request.FILES,
            instance=ressource
        )

        if form.is_valid():
            ressource = form.save(commit=False)

            if not ressource.publie_par:
                ressource.publie_par = request.user

            ressource.save()

            # 🔔 NOTIFICATION MEMBRES / CONSULTANTS
            users = User.objects.filter(
                role__in=["MEMBER", "CONSULTANT"]
            )

            for user in users:
                Notification.objects.create(
                    user=user,
                    type="RESOURCE",
                    message=f"Nouvelle ressource publiée : {ressource.titre}",
                    url=reverse("resources_list")
                )

            return redirect("bo_ressources_list")

    else:
        form = ResourceForm(instance=ressource)

    return render(
        request,
        "backoffice/cms/ressources/ressource_form.html",
        {
            "form": form,
            "ressource": ressource,
        }
    )
# -----------------------------


@area_required("bureau")
def opportunities_list(request):

    statut = request.GET.get("statut")
    visibilite = request.GET.get("visibilite")

    opportunities = Opportunity.objects.all().order_by("-cree_le")

    # filtre statut
    if statut == "active":
        opportunities = opportunities.filter(
            Q(date_limite__gte=timezone.now().date()) | Q(date_limite__isnull=True)
        )
    elif statut == "expire":
        opportunities = opportunities.filter(
            date_limite__lt=timezone.now().date()
        )

    # filtre visibilité
    if visibilite == "public":
        opportunities = opportunities.filter(reserve_aux_membres=False)
    elif visibilite == "membre":
        opportunities = opportunities.filter(reserve_aux_membres=True)

    return render(
        request,
        "backoffice/cms/opportunities/opportunities_list.html",
        {
            "opportunities": opportunities,
            "selected_statut": statut,
            "selected_visibilite": visibilite,
        }
    )

@area_required("bureau")
def opportunity_detail(request, opportunity_id):

    opportunity = get_object_or_404(Opportunity, pk=opportunity_id)

    return render(
        request,
        "backoffice/cms/opportunities/opportunity_detail.html",
        {"opportunity": opportunity}
    )

@area_required("bureau")
def opportunity_form(request, opportunity_id=None):

    opportunity = None

    if opportunity_id:
        opportunity = get_object_or_404(Opportunity, pk=opportunity_id)

    if request.method == "POST":
        form = OpportunityForm(
            request.POST,
            request.FILES,
            instance=opportunity
        )

        if form.is_valid():
            opportunity = form.save(commit=False)

            # ✅ QUI A PUBLIÉ
            if not opportunity.publie_par:
                opportunity.publie_par = request.user

            opportunity.save()
            consultants = User.objects.filter(
                role__in=["CONSULTANT", "MEMBER"]
            )

            for user in consultants:
                Notification.objects.create(
                    user=user,
                    type="OPPORTUNITY",
                    message=f"Nouvelle opportunité publiée : {opportunity.titre}",
                    url=reverse("opportunities_list")
                )
            return redirect("bo_opportunities_list")

    else:
        form = OpportunityForm(instance=opportunity)

    return render(
        request,
        "backoffice/cms/opportunities/opportunity_form.html",
        {
            "form": form,
            "opportunity": opportunity,
        }
    )


#-----------------------------
#
#-----------------------------


@area_required("bureau")
def organisations_list(request):

    filtre = request.GET.get("statut")

    organisations = (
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

    today = timezone.now().date()

    # 🔎 filtres simples
    if filtre == "actifs":
        organisations = organisations.filter(
            date_expiration__gte=today
        )

    elif filtre == "expires":
        organisations = organisations.filter(
            date_expiration__lt=today
        )

    elif filtre == "non_affilies":
        organisations = organisations.filter(est_affilie=False)

    organisations = organisations.order_by("nom")

    return render(
        request,
        "backoffice/organisations/organisations_list.html",
        {
            "organisations": organisations,
            "filtre": filtre,
        },
    )

@area_required("bureau")
def organisation_detail(request, organisation_id):

    organisation = get_object_or_404(
        Organization.objects.prefetch_related("transactions"),
        pk=organisation_id
    )

    date_form = DateAffiliationOrganisationForm(
        request.POST or None, instance=organisation,
    )
    if request.method == "POST":
        if date_form.is_valid():
            organisation.date_affiliation = date_form.cleaned_data["date_affiliation"]
            organisation.date_affiliation_verifiee = bool(organisation.date_affiliation)
            organisation.save(update_fields=["date_affiliation", "date_affiliation_verifiee"])
            messages.success(request, "Date d'affiliation enregistrée.")
            return redirect("bo_organisation_detail", organisation_id=organisation.pk)

    transactions = organisation.transactions.order_by("-date_transaction")[:10]

    return render(
        request,
        "backoffice/organisations/organisation_detail.html",
        {
            "organisation": organisation,
            "date_form": date_form,
            "transactions": transactions,
            "today": timezone.now().date(),
        }
    )


@area_required("bureau")
def organisation_form(request, organisation_id=None):

    organisation = None

    if organisation_id:
        organisation = get_object_or_404(
            Organization,
            pk=organisation_id
        )

    if request.method == "POST":

        org_form = OrganizationForm(
            request.POST,
            request.FILES,
            instance=organisation
        )

        paiement_form = PaiementCreationOrganisationForm(request.POST)

        if org_form.is_valid() and paiement_form.is_valid():

            organisation = org_form.save()

            op = paiement_form.cleaned_data["operation"]
            adh = paiement_form.cleaned_data["montant_adhesion"]
            cot = paiement_form.cleaned_data.get("montant_cotisation")
            description = paiement_form.cleaned_data.get("description")

            try:

                if op == "FULL":

                    TresorerieService.enroller_organisation(
                        user=request.user,
                        organization=organisation,
                        montant_enrolement=adh,
                        montant_cotisation=cot,
                        description=description,
                    )

                elif op == "ADHESION":

                    TresorerieService.enroller_organisation(
                        user=request.user,
                        organization=organisation,
                        montant_enrolement=adh,
                        description=description,
                    )

                messages.success(
                    request,
                    "Organisation créée et paiement enregistré."
                )

                return redirect("bo_enrolement_dashboard")

            except ValueError as e:
                messages.error(request, str(e))

    else:
        org_form = OrganizationForm(instance=organisation)
        paiement_form = PaiementCreationOrganisationForm()

    return render(
        request,
        "backoffice/organisations/organisation_form.html",
        {
            "form": org_form,
            "paiement_form": paiement_form,
            "organisation": organisation,
        }
    )




 
@area_required("bureau")
def mandat_list(request):
    mandats = Mandat.objects.all().order_by("-date_debut")
    return render(request, "backoffice/cms/governance/mandat_list.html", {"mandats": mandats})


@area_required("bureau")
def mandat_form(request, pk=None):
    instance = get_object_or_404(Mandat, pk=pk) if pk else None
    
    form = MandatForm(request.POST or None, instance=instance)

    if request.method == "POST":
        if form.is_valid():
            form.save()
            return redirect("mandat_list")

    return render(request, "backoffice/cms/governance/mandat_form.html", {
        "form": form,
        "mandat": instance 
    })
@area_required("bureau")
def mandat_detail(request, pk):
    mandat = get_object_or_404(Mandat, pk=pk)

    membres = BoardMembership.objects.filter(
        mandat=mandat
    ).select_related("membership__user", "role")

    return render(request, "backoffice/cms/governance/mandat_detail.html", {
        "mandat": mandat,
        "membres": membres
    })


@require_POST
@area_required("bureau")
def mandat_approuver_mot(request, pk):
    mandat = get_object_or_404(Mandat, pk=pk)
    if not (mandat.mot_president_fr or mandat.mot_president_en or mandat.mot_president):
        messages.error(request, "Renseignez le mot du président avant de le valider.")
    else:
        mandat.mot_president_approuve = True
        mandat.mot_president_approuve_par = request.user
        mandat.mot_president_approuve_le = timezone.now()
        mandat.save(update_fields=[
            "mot_president_approuve", "mot_president_approuve_par", "mot_president_approuve_le",
        ])
        messages.success(request, "Le mot du président est validé pour publication.")
    return redirect("mandat_detail", pk=pk)
 
@area_required("bureau")
def mandat_toggle(request, pk):
    mandat = get_object_or_404(Mandat, pk=pk)
    
    # Inversion du statut
    mandat.actif = not mandat.actif
    
    try:
        # On force la sauvegarde du champ spécifique
        mandat.save(update_fields=['actif']) 
        messages.success(request, f"Le mandat est désormais {'actif' if mandat.actif else 'clôturé'}.")
    except Exception as e:
        messages.error(request, f"Erreur lors de la mise à jour : {str(e)}")

    return redirect("mandat_list")

@area_required("bureau")
def boardmembership_add(request, mandat_id):
    mandat = get_object_or_404(Mandat, pk=mandat_id)

    form = BoardMembershipForm(request.POST or None, mandat=mandat)

    if form.is_valid():
        instance = form.save(commit=False)
        instance.mandat = mandat
        instance.save()
        return redirect("mandat_detail", pk=mandat.id)

    return render(request, "backoffice/cms/governance/boardmembership_form.html", {
        "form": form,
        "mandat": mandat
    })
 
@area_required("bureau")
def boardmembership_update(request, pk):
    membership = get_object_or_404(BoardMembership, pk=pk)

    form = BoardMembershipForm(request.POST or None, instance=membership)

    if form.is_valid():
        form.save()
        return redirect("mandat_detail", pk=membership.mandat.id)

    return render(request, "backoffice/cms/governance/boardmembership_form.html",
     {
        "form": form,
        "mandat": membership.mandat
    })

@area_required("bureau")
def boardmembership_delete(request, pk):
    membership = get_object_or_404(BoardMembership, pk=pk)
    mandat_id = membership.mandat.id

    if request.method == "POST":
        membership.delete()
        return redirect("mandat_detail", pk=mandat_id)

    return render(request, "backoffice/cms/governance/confirm_delete.html", {
        "membership": membership
    }) 
 
@area_required("bureau")
def boardrole_list(request):
    roles = BoardRole.objects.all()
    return render(request, "backoffice/cms/governance/boardrole_list.html", {
        "roles": roles
    })

@area_required("bureau")
def boardrole_create(request):
    form = BoardRoleForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect("boardrole_list")

    return render(request, "backoffice/cms/governance/boardrole_form.html", {
        "form": form,
        "title": "Créer une fonction"
    })

@area_required("bureau")
def boardrole_update(request, pk):
    role = get_object_or_404(BoardRole, pk=pk)
    form = BoardRoleForm(request.POST or None, instance=role)

    if form.is_valid():
        form.save()
        return redirect("boardrole_list")

    return render(request, "backoffice/cms/governance/boardrole_form.html", {
        "form": form,
        "title": "Modifier la fonction"
    })
 
@area_required("bureau")
def boardrole_toggle(request, pk):
    role = get_object_or_404(BoardRole, pk=pk)
    role.actif = not role.actif
    role.save()
    return redirect("boardrole_list")


from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from cms.models import Gallery, Photo 
from cms.forms import GalleryForm, PhotoForm

@area_required("bureau")
def gallery_list(request):
    # Alignement sur le champ 'created_at' du modèle
    galleries = Gallery.objects.all().order_by('-created_at')
    return render(request, 'backoffice/cms/gallery/gallery_list.html', {'galleries': galleries})

@area_required("bureau")
def gallery_create(request):
    if request.method == 'POST':
        form = GalleryForm(request.POST, request.FILES)
        if form.is_valid():
            gallery = form.save()
            messages.success(request, "Galerie créée. Ajoutez des photos maintenant.")
            # Redirection vers le détail (slug ou pk selon ton urls.py)
            return redirect('gallery_detail', pk=gallery.pk)
    else:
        form = GalleryForm()
    return render(request, 'backoffice/cms/gallery/gallery_form.html', {'form': form})

@area_required("bureau")
def gallery_update(request, pk): # Changé slug -> pk
    gallery = get_object_or_404(Gallery, pk=pk) # Changé slug -> pk
    if request.method == 'POST':
        form = GalleryForm(request.POST, request.FILES, instance=gallery)
        if form.is_valid():
            form.save()
            messages.success(request, "La galerie a été mise à jour avec succès.")
            # CORRECTION : On redirige vers pk, pas slug
            return redirect('gallery_detail', pk=gallery.pk)
    else:
        form = GalleryForm(instance=gallery)
    
    return render(request, 'backoffice/cms/gallery/gallery_form.html', {
        'form': form,
        'gallery': gallery,
        'is_update': True
    })


@area_required("bureau")
def gallery_detail(request, pk):
    gallery = get_object_or_404(Gallery, pk=pk)
    # Alignement sur le related_name='photos'
    photos = gallery.photos.all()
    
    if request.method == 'POST':
        # On utilise PhotoForm pour l'ajout multiple de photos
        form = PhotoForm(request.POST, request.FILES)
        if form.is_valid():
            new_photos = form.cleaned_data.get('images') # Nom du champ dans PhotoForm
            if new_photos:
                for f in new_photos:
                    # Création des instances de Photo
                    Photo.objects.create(
                        gallery=gallery, 
                        image=f, 
                        title=f.name, # Utilise le nom du fichier par défaut
                        uploaded_by=request.user
                    )
                messages.success(request, f"{len(new_photos)} photos ajoutées.")
            return redirect('gallery_detail', pk=gallery.pk)
    else:
        form = PhotoForm(initial={'gallery': gallery})
    
    return render(request, 'backoffice/cms/gallery/gallery_detail.html', {
        'gallery': gallery,
        'photos': photos,
        'photo_form': form # On passe le formulaire de photo au template
    })


@area_required("bureau")
def gallery_photo_delete(request, pk):
    photo = get_object_or_404(Photo, pk=pk)
    # On récupère le PK de la galerie au lieu du slug
    gallery_id = photo.gallery.pk if photo.gallery else None
    
    if request.method == 'POST':
        photo.delete()
        messages.success(request, "La photo a été supprimée.")
        
    if gallery_id:
        # CORRECTION ICI : pk au lieu de slug
        return redirect('gallery_detail', pk=gallery_id)
    return redirect('gallery_list')

@area_required("bureau")
def gallery_delete(request, pk):
    gallery = get_object_or_404(Gallery, pk=pk)
    if request.method == 'POST':
        gallery.delete()
        messages.success(request, "La galerie a été supprimée.")
        return redirect('gallery_list')
    return render(request, 'backoffice/cms/gallery/gallery_confirm_delete.html', {'gallery': gallery})

@area_required("bureau")
def gallery_image_delete(request, pk):
    # Alignement sur le modèle Photo
    photo = get_object_or_404(Photo, pk=pk)
    gallery_pk = photo.gallery.pk if photo.gallery else None
    if request.method == 'POST':
        photo.delete()
        messages.success(request, "Photo supprimée.")
    
    if gallery_pk:
        return redirect('gallery_detail', pk=gallery_pk)
    return redirect('gallery_list')


# ---------------------------------------------------------------------------
# Paramètres de l'association (coordonnées et tarifs affichés sur le site)
# ---------------------------------------------------------------------------

class ParametresForm(forms.ModelForm):
    class Meta:
        model = ParametresAssociation
        exclude = ["modifie_le"]
        widgets = {
            "adresse": forms.Textarea(attrs={"rows": 3}),
            "date_creation": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            classe = "textarea textarea-bordered w-full" if isinstance(champ.widget, forms.Textarea) else "input input-bordered w-full"
            champ.widget.attrs["class"] = classe


@area_required("administration")
def parametres_association(request):
    parametres = ParametresAssociation.charger()
    form = ParametresForm(request.POST or None, instance=parametres)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Paramètres enregistrés: le site public les affiche aussitôt.")
        return redirect("bo_parametres")

    return render(request, "backoffice/parametres/form.html", {"form": form})



# ---------------------------------------------------------------------------
# Suivi des sanctions (Bureau)
# ---------------------------------------------------------------------------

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



# ---------------------------------------------------------------------------
# Lettre d'information: abonnés (Bureau)
# ---------------------------------------------------------------------------

@area_required("bureau")
def newsletter_abonnes(request):
    from web_public.models import AbonneNewsletter, EditionNewsletter

    statut = request.GET.get("statut", "")
    abonnes = AbonneNewsletter.objects.all()
    if statut in dict(AbonneNewsletter.STATUT_CHOICES):
        abonnes = abonnes.filter(statut=statut)
    recherche = request.GET.get("q", "").strip()
    if recherche:
        abonnes = abonnes.filter(email__icontains=recherche)

    comptes = {c["statut"]: c["n"] for c in AbonneNewsletter.objects.values("statut").annotate(n=Count("id"))}
    return render(request, "backoffice/newsletter/abonnes.html", {
        "abonnes": abonnes[:500],
        "statut": statut,
        "recherche": recherche,
        "statuts": AbonneNewsletter.STATUT_CHOICES,
        "comptes": comptes,
        "editions": EditionNewsletter.objects.all()[:10],
    })


@require_POST
@area_required("bureau")
def newsletter_abonne_action(request, pk):
    """Désabonnement manuel, ou suppression définitive (droit à l'effacement)."""
    from web_public import newsletter
    from web_public.models import AbonneNewsletter

    abonne = get_object_or_404(AbonneNewsletter, pk=pk)
    action = request.POST.get("action")
    if action == "desabonner":
        newsletter.desabonner(abonne.jeton)
        messages.success(request, f"{abonne.email} est désabonné.")
    elif action == "supprimer":
        email = abonne.email
        abonne.delete()
        messages.success(request, f"{email} a été supprimé définitivement de la liste.")
    else:
        messages.error(request, "Action inconnue.")
    return redirect("bo_newsletter")


@area_required("bureau")
def newsletter_export(request):
    """Export CSV des abonnés confirmés."""
    import csv

    from django.http import HttpResponse
    from web_public.models import AbonneNewsletter

    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = 'attachment; filename="abonnes-newsletter.csv"'
    reponse.write("\ufeff")  # Excel
    ecrivain = csv.writer(reponse, delimiter=";")
    ecrivain.writerow(["email", "langue", "inscrit le", "confirmé le"])
    for a in AbonneNewsletter.objects.filter(statut="CONFIRME").order_by("email"):
        ecrivain.writerow([a.email, a.langue, a.cree_le.date().isoformat(), a.confirme_le.date().isoformat() if a.confirme_le else ""])
    return reponse
