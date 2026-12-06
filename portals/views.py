# --- DJANGO ---
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView, DetailView
from django.db.models import Count,Q,Exists, OuterRef,F
from django.views.generic import CreateView
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.utils.timesince import timesince
from django.contrib import messages

from django.db import IntegrityError, transaction
from django.contrib.auth import logout
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.contrib.auth import authenticate, login

from amee.access import has_area_access
from amee.mailing import absolute_url, login_url, send_mail_logged, send_password_setup_email
from portals.decorators import portal_access_required
from portals.mixins import PortalAccessMixin
from django.db.models import Count, Sum
from django.db import models
from django.db.models import Case, When, Value, IntegerField


from django.core.mail import send_mail
 
from datetime import timedelta

    
# --- DJANGO REST FRAMEWORK ---



# --- APPS LOCALES (AMEE) ---
from accounts.models import User
from portals.models import Notification
from django.urls import reverse
from roster.models import CatalogProposal, ConsultantCertification, ConsultantExperience, ConsultantProfile, SecteurActivite
from roster import reglement
from missions.models import Mission, MissionDocument,MissionApplication
 
from interactions.models import ContactRequest, DemandeContact
from interactions import services as contacts
from interactions.services import DemandeImpossible, acces_contact_annotation, derniere_demande
from quality_control.models import Feedback

from cms.models import Opportunity,Resource,Article

from roster.forms import (
    CatalogProposalForm,
    ConsultantApplicationForm,
    ConsultantDisponibiliteForm,
    ConsultantCertificationFormSet,
    ConsultantExperienceFormSet,
)

from missions.forms import MissionCreateForm,MissionApplicationForm

from quality_control.forms import FeedbackForm
from portals.forms import ClientProfileForm
from memberships.forms import MemberEditForm
 

# --
 
from django.http import FileResponse
 
 

from tresorerie.models import Transaction
 
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login


# ==========================================
# 1. AUTHENTIFICATION COMMUNE
# ==========================================
from django.shortcuts import render, redirect
from .forms import AdhesionDossierForm, CandidatRegistrationForm, ClientRegistrationForm, CustomSetPasswordForm
from django.utils.http import url_has_allowed_host_and_scheme
from amee import antiabus, inscription
from django.contrib.auth import get_user_model
from memberships.models import Membership
from portals.models import ClientProfile
import secrets

User = get_user_model()
from django.contrib import messages

def _message_inscription(request, tag, envoye, efface_brouillon=True):
    """Message d'après inscription. Identique pour une inscription saine et une inscription écartée."""
    tags = tag if efface_brouillon else ""
    if envoye:
        messages.success(
            request,
            "Inscription enregistrée. Consultez votre email pour confirmer votre adresse et choisir votre mot de passe.",
            extra_tags=tags,
        )
    else:
        messages.warning(
            request,
            "Votre inscription est enregistrée, mais l'email de confirmation n'a pas pu être envoyé. "
            "Utilisez « Je n'ai pas reçu mon email » ou contactez l'AMEE.",
            extra_tags=tags,
        )


def _notifier_compte_existant(email):
    """Adresse déjà inscrite: on ne le dit pas au visiteur, on prévient le titulaire par email."""
    from django.urls import reverse
    message = (
        "Bonjour,\n\n"
        "Une inscription vient d'être demandée avec cette adresse, mais elle possède déjà un compte AMEE.\n\n"
        f"Pour vous connecter : {login_url()}\n"
        f"Mot de passe oublié : {absolute_url(reverse('password_reset'))}\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, ignorez simplement cet email.\n\n"
        "L'équipe AMEE"
    )
    send_mail_logged("Votre compte AMEE existe déjà", message, email)


def register_view(request):
    """Inscription publique: pourvoyeur d'emploi ou candidat à l'adhésion.

    Même règle pour les deux: contrôle anti-abus, puis email de confirmation envoyé
    seulement aux inscriptions saines. Le compte reste inactif jusqu'à la confirmation.
    Le candidat ne donne ici que ses informations de contact; ses pièces viennent ensuite.
    """

    user_type = request.GET.get("type")

    client_form = ClientRegistrationForm()
    member_form = CandidatRegistrationForm()

    if request.method == "POST":

        user_type = request.POST.get("user_type")

        # ================= POURVOYEUR D'EMPLOI =================
        if user_type == "client":

            client_form = ClientRegistrationForm(request.POST)

            if client_form.is_valid():

                data = client_form.cleaned_data
                email = data["email_pro"].lower()

                raison = antiabus.controler_formulaire(request, "inscription", email)
                if raison:
                    # Réponse identique à une inscription normale, sans compte ni email.
                    antiabus.journaliser_blocage(request, "inscription", raison)
                    _message_inscription(request, "client-registration", True, efface_brouillon=False)
                    return redirect("login")

                if User.objects.filter(email=email).exists():
                    antiabus.enregistrer_soumission(request, "inscription", email)
                    _notifier_compte_existant(email)
                    _message_inscription(request, "client-registration", True)
                    return redirect("login")

                else:
                    antiabus.enregistrer_soumission(request, "inscription", email)

                    user = inscription.creer_compte_inactif(
                        email=email, role="CLIENT", first_name=data["nom_contact"],
                    )
                    ClientProfile.objects.create(
                        user=user,
                        est_verifie=False,
                        statut_onboarding="EMAIL_A_CONFIRMER",
                        **data
                    )

                    envoye = inscription.envoyer_confirmation(user)
                    _message_inscription(request, "client-registration", envoye)
                    return redirect("login")

        # ================= CANDIDAT A L'ADHESION =================
        elif user_type == "member":

            member_form = CandidatRegistrationForm(request.POST)

            if member_form.is_valid():

                data = member_form.cleaned_data
                email = data["email"]

                raison = antiabus.controler_formulaire(request, "inscription", email)
                if raison:
                    antiabus.journaliser_blocage(request, "inscription", raison)
                    _message_inscription(request, "member-registration", True, efface_brouillon=False)
                    return redirect("login")

                if User.objects.filter(email=email).exists():
                    antiabus.enregistrer_soumission(request, "inscription", email)
                    _notifier_compte_existant(email)
                    _message_inscription(request, "member-registration", True)
                    return redirect("login")
                else:
                    antiabus.enregistrer_soumission(request, "inscription", email)

                    user = inscription.creer_compte_inactif(
                        email=email, role="VISITEUR",
                        first_name=data["first_name"], last_name=data["last_name"],
                        phone=data["phone"], pays_residence=data["pays_residence"],
                        donnees_acceptees=data["accepte_donnees"],
                    )

                    envoye = inscription.envoyer_confirmation(user)
                    _message_inscription(request, "member-registration", envoye)
                    return redirect("login")

    return render(request, "auth/register.html", {
        "client_form": client_form,
        "member_form": member_form,
        "user_type": user_type,
        "antiabus_jeton": antiabus.jeton_formulaire(),
        "antiabus_piege": antiabus.PIEGE,
    })


def confirmer_inscription(request, token):
    """Le lien de l'email: confirme l'adresse et fait choisir le mot de passe, en une seule action."""

    user = inscription.lire_jeton(token)

    if user is None:
        return render(request, "auth/confirmation_invalide.html", status=400)

    if user.email_confirme_le and user.is_active:
        messages.info(request, "Votre adresse est déjà confirmée. Connectez-vous.")
        return redirect("login")

    form = CustomSetPasswordForm(user, request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        inscription.activer_compte(user)
        login(request, user)
        messages.success(request, "Adresse confirmée. Bienvenue à l'AMEE.")
        return redirect_user_by_role(user)

    return render(request, "auth/confirmer_inscription.html", {"form": form, "compte": user})


def renvoyer_confirmation(request):
    """Renvoie le lien de confirmation. La réponse est toujours la même, que le compte existe ou non."""

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        raison = antiabus.controler_formulaire(request, "renvoi", email)
        if raison:
            antiabus.journaliser_blocage(request, "renvoi", raison)
        else:
            antiabus.enregistrer_soumission(request, "renvoi", email)
            user = User.objects.filter(email=email, email_confirme_le__isnull=True).first()
            if user:
                inscription.envoyer_confirmation(user)

        messages.success(
            request,
            "Si une inscription en attente de confirmation existe pour cette adresse, un nouvel email vient d'être envoyé.",
        )
        return redirect("login")

    return render(request, "auth/renvoyer_confirmation.html", {
        "antiabus_jeton": antiabus.jeton_formulaire(),
        "antiabus_piege": antiabus.PIEGE,
    })


# ==========================================
# Espace du candidat à l'adhésion (étape 2)
# ==========================================

@login_required
def adhesion_dossier(request):
    """Espace limité du candidat: éligibilité et pièces justificatives, puis suivi de l'examen."""

    user = request.user

    if user.role != "VISITEUR":
        return redirect_user_by_role(user)

    membership = getattr(user, "membership", None)

    if membership is None:
        form = AdhesionDossierForm(request.POST or None, request.FILES or None)

        if request.method == "POST" and form.is_valid():
            dossier = form.save(commit=False)
            dossier.user = user
            dossier.save()
            messages.success(
                request,
                "Votre dossier a été transmis. Le Bureau l'examine; vous serez informé de la suite.",
                extra_tags="adhesion-dossier",
            )
            return redirect("adhesion_dossier")

        return render(request, "candidat/dossier.html", {"form": form, "etape": "DOSSIER_A_COMPLETER"})

    return render(request, "candidat/dossier.html", {"membership": membership, "etape": user.etape_inscription})


def plateforme_login(request):
    suite = request.POST.get("next") or request.GET.get("next") or ""
    suite_sure = suite if url_has_allowed_host_and_scheme(
        suite, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ) else ""

    if request.user.is_authenticated:
        # Évite que quelqu'un déjà connecté ne repasse par le login
        return redirect(suite_sure) if suite_sure else redirect_user_by_role(request.user)

    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password")

        if antiabus.connexion_bloquee(request, email):
            return render(
                request,
                "auth/login.html",
                {"error": "Trop de tentatives. Patientez quelques minutes avant de réessayer", "email": email, "next": suite_sure},
                status=429,
            )

        user = authenticate(request, email=email, password=password)

        if user:
            login(request, user)
            return redirect(suite_sure) if suite_sure else redirect_user_by_role(user)

        antiabus.noter_echec_connexion(request, email)
        return render(
            request,
            "auth/login.html",
            {"error": "Identifiants invalides", "email": email, "next": suite_sure}
        )

    return render(request, "auth/login.html", {"next": suite_sure})

def redirect_user_by_role(user):
    """
    Fonction utilitaire pour centraliser la logique de redirection
    """
    # Un membre-consultant qui siège aussi au Bureau arrive d'abord sur
    # son espace de travail administratif. Il garde un raccourci vers son portail.
    if has_area_access(user, "tableau_de_bord"):
        return redirect("bo_dashboard")

    # 1. Le client va sur son interface dédiée
    if user.role == "CLIENT":
        return redirect("client-dashboard")

    # 2. Les Membres et Consultants vont sur le portail unique /espace/

    if user.role in ["CONSULTANT", "MEMBER"]:
        return redirect("portal_dashboard")

    # 2 bis. Le candidat à l'adhésion va dans son espace limité
    if user.role == "VISITEUR":
        return redirect("adhesion_dossier")

    # Fallback par défaut
    return redirect("login")

def plateforme_logout(request):
    logout(request)
    return redirect("login")


# ###########################################
#
# 2. ESPACE CLIENT (Institutions/Recruteurs)
#
# ###########################################

# ==========================================
#  CLIENT DASHBBOARD
# ==========================================

@login_required
@portal_access_required("client")
def client_dashboard(request):

    missions = (
        Mission.objects
        .filter(client=request.user)
        .annotate(nb_contacts=Count("contacts", distinct=True))
        .order_by("-cree_le")
    )

    demandes_en_attente = ContactRequest.objects.filter(
        mission__client=request.user,
        statut="ENVOYE"
    ).count()

    feedbacks_en_attente = ContactRequest.objects.filter(
        mission__client=request.user,
        statut="MISSION_TERMINEE",
        feedback__isnull=True
    ).count()

    articles_recents = Article.objects.filter(
        publie=True,
        date_publication__lte=timezone.now(),
    ).order_by("-date_publication")[:3]

    candidatures_a_traiter = MissionApplication.objects.filter(
        mission__client=request.user,
        statut="EN_ATTENTE",
    ).count()
    demandes_directes_en_attente = DemandeContact.objects.filter(
        pourvoyeur=request.user,
        statut="EN_ATTENTE",
    ).count()

    # activité récente
    derniers_contacts = (
        ContactRequest.objects
        .filter(mission__client=request.user)
        .select_related("mission", "consultant", "consultant__profil_roster")
        .order_by("-cree_le")[:5]
    )

    return render(
        request,
        "clients/dashboard.html",
        {
            "missions": missions[:3],
            "demandes_en_attente": demandes_en_attente,
            "feedbacks_en_attente": feedbacks_en_attente,
            "candidatures_a_traiter": candidatures_a_traiter,
            "demandes_directes_en_attente": demandes_directes_en_attente,
            "derniers_contacts": derniers_contacts,
            "articles_recents": articles_recents,
        },
    )

# ================================
#  Gestion des Missions (Besoins)
#=================================

class ClientMissionCreateView(PortalAccessMixin,LoginRequiredMixin, CreateView):
  
    access_level = "client"
    model = Mission
    form_class = MissionCreateForm
    template_name = "clients/missions/create_mission.html"

    def form_valid(self, form):
        form.instance.client = self.request.user
        if form.instance.type_publication == "PUBLIQUE":
            form.instance.publie_le = timezone.now()
        consultants = User.objects.filter(
            role="CONSULTANT",
            profil_roster__statut="VALIDE"
        )

        for consultant in consultants:
            Notification.objects.create(
                user=consultant,
                type="MISSION_PUBLIQUE",
                message=f"Nouvelle mission publiée : {form.instance.titre}",
                url=reverse("consultant_mission_list")
            )
        return super().form_valid(form)

    def get_success_url(self):
        return reverse(
            "client_mission_detail",
            kwargs={"pk": self.object.id},
        )
    
@login_required
@portal_access_required("client")
@require_POST
def mission_close(request, pk):

    mission = get_object_or_404(
        Mission,
        pk=pk,
        client=request.user
    )

    if mission.statut == "TERMINEE":
        messages.info(request, "Cette mission est déjà clôturée.")
        return redirect("client_mission_detail", pk=pk)

    with transaction.atomic():
        from workflow.transitions import transition_status
        transition_status(mission, "TERMINEE", actor=request.user, reason="Clôture par le pourvoyeur")
        for contact in mission.contacts.filter(statut="MISSION_CONFIRME"):
            contact.terminer(par=request.user)
        for contact in mission.contacts.filter(statut="ENVOYE"):
            transition_status(contact, "SANS_SUITE", actor=request.user, reason="Mission clôturée")
        for application in mission.applications.filter(statut="EN_ATTENTE"):
            transition_status(application, "MISSION_CLOTUREE", actor=request.user, reason="Mission clôturée sans décision")

    messages.success(request, "Mission clôturée.")

    return redirect("client_mission_detail", pk=pk)

 
class ClientMissionListView(PortalAccessMixin, LoginRequiredMixin, ListView):

    access_level = "client"
    template_name = "clients/missions/liste_missions.html"
    context_object_name = "missions"

    def get_queryset(self):

        since = timezone.now() - timedelta(hours=24)

        recent_applications = MissionApplication.objects.filter(
            mission=OuterRef("pk"),
            cree_le__gte=since
        )

        recent_responses = ContactRequest.objects.filter(
            mission=OuterRef("pk"),
            statut="MISSION_CONFIRME",
            cree_le__gte=since
        )

        return (
            Mission.objects
            .filter(client=self.request.user)
            .annotate(
                nb_contacts=Count("contacts", distinct=True),
                nb_applications=Count("applications", distinct=True),
                has_new_application=Exists(recent_applications),
                has_new_response=Exists(recent_responses),
            )
            .order_by("-cree_le")
        )

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)

        missions = context["missions"]

        context["today"] = timezone.now().date()

        context["total_applications"] = sum(
            mission.nb_applications for mission in missions
        )

        context["missions_actives"] = missions.filter(
            statut="ACTIVE"
        ).count()

        return context

class ClientMissionDetailView(PortalAccessMixin,LoginRequiredMixin, DetailView):
   
    access_level = "client"
    template_name = "clients/missions/detail_mission.html"
    model = Mission
    context_object_name = "mission"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        mission = self.object
       
        historique = []

        # création mission
        historique.append({
            "date": mission.cree_le,
            "label": "Mission créée",
        })

        # demandes envoyées
        for contact in mission.contacts.all():
            historique.append({
                "date": contact.cree_le,
                "label": f"Demande envoyée à {contact.consultant.get_full_name()}",
            })

            if contact.statut == "MISSION_CONFIRME":
                historique.append({
                    "date": contact.cree_le,
                    "label": f"{contact.consultant.get_full_name()} a accepté",
                })

            if contact.statut == "MISSION_TERMINEE":
                historique.append({
                    "date": contact.cree_le,
                    "label": "Mission terminée",
                })

        # documents
        for doc in mission.documents.all():
            historique.append({
                "date": doc.cree_le,
                "label": f"Document ajouté : {doc.nom}",
            })

        context["historique"] = sorted(
            historique,
            key=lambda x: x["date"],
            reverse=True
        )

        applications = list(mission.applications.select_related(
            "consultant",
            "consultant__membership"
        ))
        contacts_by_consultant = {
            contact.consultant_id: contact for contact in mission.contacts.select_related("consultant")
        }
        for application in applications:
            application.contact_request = contacts_by_consultant.get(application.consultant_id)
        today = timezone.now().date()

        date_limite_cloture = None
        mission_en_retard = False

        if mission.date_fin:
            date_limite_cloture = mission.date_fin + timedelta(days=1)

            if today > date_limite_cloture and mission.statut != "TERMINEE":
                mission_en_retard = True

        context["mission_en_retard"] = mission_en_retard
        context["date_limite_cloture"] = date_limite_cloture
        context["applications"] = applications
        context["applications_total"] = len(applications)
        context["applications_attente"] = [application for application in applications if application.statut == "EN_ATTENTE"]
        context["applications_retenues"] = [application for application in applications if application.statut == "RETENU"]
        context["applications_refusees"] = [application for application in applications if application.statut == "REFUSE"]
        context["applications_cloturees"] = [application for application in applications if application.statut == "MISSION_CLOTUREE"]
        return context

    def get_queryset(self):
        return (
            Mission.objects
            .filter(client=self.request.user)
            .prefetch_related(
                "documents",

                "contacts__consultant__profil_roster"
            )
        )

@login_required
@portal_access_required("client")
def detail_postulation_consultant(request, pk):

    application = get_object_or_404(
        MissionApplication.objects.select_related("consultant"),
        pk=pk,
        mission__client=request.user
    )

    return render(
        request,
        "clients/missions/detail_postulation_consultant.html",
        {
            "application": application,
            "consultant": application.consultant,
            "mission": application.mission,
        }
    )


@login_required
@portal_access_required("client")
def mission_add_document(request, mission_id):

    mission = get_object_or_404(
        Mission,
        id=mission_id,
        client=request.user
    )

    if request.method == "POST" and request.FILES.get("fichier"):

        MissionDocument.objects.create(
            mission=mission,
            fichier=request.FILES["fichier"],
            nom=request.POST.get("nom") or request.FILES["fichier"].name,
            type_document=request.POST.get("type_document", "AUTRE"),
            upload_par=request.user,
        )

    return redirect("client_mission_detail", pk=mission.id)

@login_required
@portal_access_required("client")
@require_POST
def application_update_status(request, pk, action):

    application = get_object_or_404(
        MissionApplication,
        pk=pk,
        mission__client=request.user
    )

    if action not in {"retenu", "refuse"} or application.statut != "EN_ATTENTE":
        messages.info(request, "Cette candidature a déjà reçu une décision.")
        return redirect("client_mission_detail", pk=application.mission.pk)
    if action == "retenu" and application.mission.statut != "ACTIVE":
        messages.error(request, "Cette mission n’est plus active; la candidature ne peut pas être retenue.")
        return redirect("client_mission_detail", pk=application.mission.pk)

    with transaction.atomic():
        from workflow.transitions import transition_status
        transition_status(
            application, "RETENU" if action == "retenu" else "REFUSE",
            actor=request.user, reason="Décision sur candidature",
        )
        if action == "retenu":
            contact, created = ContactRequest.objects.get_or_create(
                mission=application.mission,
                consultant=application.consultant,
                defaults={
                    "client": application.mission.client,
                    "initie_par": "CLIENT",
                    "message": "Votre candidature a été retenue. Veuillez répondre à cette invitation.",
                    "application": application,
                },
            )
            if created:
                Notification.objects.create(
                    user=application.consultant,
                    type="NEW_SOLLICITATION",
                    message=f"Votre candidature a été retenue. Une invitation vous attend pour la mission « {application.mission.titre} ».",
                    url=reverse("consultant_sollicitation_detail", args=[contact.pk]),
                )
        else:
            Notification.objects.create(
                user=application.consultant,
                type="MISSION_APPLICATION",
                message=f"Votre candidature à la mission « {application.mission.titre} » n’a pas été retenue.",
                url=reverse("consultant_mission_detail", args=[application.mission.id]),
            )

    messages.success(request, "La décision a été enregistrée.")

    return redirect("client_mission_detail", pk=application.mission.pk) 



# ================================
#  Roster & Experts (Vue Client)
#=================================
   
class ExpertListView(PortalAccessMixin,LoginRequiredMixin, ListView):
    
    access_level = "client"
    template_name = "clients/experts/liste_experts.html"
    context_object_name = "experts"

    def get_queryset(self):

        client = self.request.user

        collaborations = ContactRequest.objects.filter(
            mission__client=client,
            consultant=OuterRef("user"),
            statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"],
        )

        queryset = (
            ConsultantProfile.publies()
            .select_related("user")
            .prefetch_related("secteurs_structures__secteur", "zones_structurees__zone")
            .annotate(
                deja_collabore=Exists(collaborations),
                acces_contact=acces_contact_annotation(client),
            )
            .order_by("-deja_collabore", "-date_validation")
        )

        # ---------------- FILTERS ----------------

        filtre = self.request.GET.get("filtre")

        if filtre == "connus":
            queryset = queryset.filter(deja_collabore=True)

        elif filtre == "nouveaux":
            queryset = queryset.filter(deja_collabore=False)

        elif filtre == "recommandes":
            queryset = queryset.filter(recommande_amee=True)

        recherche = self.request.GET.get("q", "").strip()
        if recherche:
            queryset = queryset.filter(
                Q(titre_professionnel__icontains=recherche)
                | Q(resume_public__icontains=recherche)
                | Q(domaines_expertise__icontains=recherche)
                | Q(domaines_autres__icontains=recherche)
                | Q(secteurs_autres__icontains=recherche)
                | Q(zones_autres__icontains=recherche)
                | Q(expertises_structurees__partage_client=True,
                    expertises_structurees__expertise__libelle__icontains=recherche)
                | Q(expertises_structurees__partage_client=True,
                    expertises_structurees__precision_libre__icontains=recherche)
                | Q(secteurs_structurees__partage_client=True,
                    secteurs_structurees__secteur__libelle__icontains=recherche)
                | Q(publication_publique=True, user__first_name__icontains=recherche)
                | Q(publication_publique=True, user__last_name__icontains=recherche)
                | Q(acces_contact=True, user__first_name__icontains=recherche)
                | Q(acces_contact=True, user__last_name__icontains=recherche)
            ).distinct()

        secteur = self.request.GET.get("secteur", "").strip()
        if secteur:
            queryset = queryset.filter(
                secteurs_structurees__partage_client=True,
                secteurs_structurees__secteur__code=secteur,
            ).distinct()

        localisation = self.request.GET.get("localisation")

        if localisation:
            queryset = queryset.filter(
                Q(user__pays_residence__icontains=localisation)
                | Q(
                    zones_structurees__partage_client=True,
                    zones_structurees__zone__libelle__icontains=localisation,
                )
                | Q(zones_autres__icontains=localisation)
                | Q(zones_structurees__isnull=True, experience_geographique__icontains=localisation)
            ).distinct()

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["secteurs_catalogue"] = SecteurActivite.objects.filter(est_actif=True).order_by("ordre", "libelle")
        secteur_code = self.request.GET.get("secteur", "").strip()
        context["secteur_selectionne"] = SecteurActivite.objects.filter(
            code=secteur_code, est_actif=True
        ).first() if secteur_code else None
        context["nombre_experts"] = self.object_list.count()
        context["filtres_actifs"] = [
            valeur for valeur in (
                self.request.GET.get("q", "").strip(),
                self.request.GET.get("secteur", "").strip(),
                self.request.GET.get("localisation", "").strip(),
            ) if valeur
        ]
        return context
   
class ClientExpertDetailView(PortalAccessMixin,LoginRequiredMixin, DetailView):
    
    access_level = "client"
    template_name = "clients/experts/detail_expert.html"
    context_object_name = "expert"
    model = ConsultantProfile
    pk_url_kwarg = "consultant_id"

    def get_queryset(self):

        client = self.request.user

        collaborations = ContactRequest.objects.filter(
            mission__client=client,
            consultant=OuterRef("user"),
            statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"],
        )

        return (
            ConsultantProfile.publies()
            .select_related("user")
            .prefetch_related("secteurs_structures__secteur", "zones_structurees__zone")
            .annotate(
                deja_collabore=Exists(collaborations),
                acces_contact=acces_contact_annotation(client),
            )
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        expert_user = self.object.user

        context["missions_client"] = (
            self.request.user.missions
            .all()
            .order_by("-cree_le")
        )

        context["demande_contact"] = derniere_demande(self.request.user, expert_user)

        # nombre collaborations
        context["nb_collaborations"] = (
            ContactRequest.objects.filter(
                mission__client=self.request.user,
                consultant=expert_user,
                statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"],
            ).count()
        )

        return context


# ==========================================
# Mise en contact (pourvoyeur -> consultant)
# ==========================================

@login_required
@portal_access_required("client")
def demander_mise_en_contact(request, consultant_id):
    """Le pourvoyeur d'emploi demande à entrer en contact avec un consultant du roster."""

    profil = get_object_or_404(ConsultantProfile.publies(), pk=consultant_id)

    if request.method != "POST":
        return redirect("client_expert_detail", consultant_id=profil.pk)

    mission = None
    mission_id = request.POST.get("mission")
    if mission_id:
        mission = request.user.missions.filter(pk=mission_id).first()

    try:
        demande = contacts.creer_demande(
            request.user, profil.user, message=request.POST.get("message", ""), mission=mission
        )
    except DemandeImpossible as erreur:
        messages.error(request, str(erreur))
        return redirect("client_expert_detail", consultant_id=profil.pk)

    organisme = getattr(getattr(request.user, "client_profile", None), "nom_entreprise", "") or request.user.email
    lien = reverse("mises_en_contact")
    Notification.objects.create(
        user=profil.user,
        type="NEW_SOLLICITATION",
        message=f"{organisme} souhaite entrer en contact avec vous.",
        url=lien,
    )
    send_mail_logged(
        "Une demande de mise en contact vous attend - AMEE",
        (
            f"Bonjour,\n\n{organisme} souhaite entrer en contact avec vous via la plateforme de l'AMEE.\n"
            f"Vous décidez de l'accepter ou de la refuser; rien n'est partagé avant votre réponse.\n\n"
            f"Répondre : {absolute_url(lien)}\n\nL'équipe AMEE"
        ),
        profil.user.email,
    )

    messages.success(request, "Votre demande a été envoyée. Le consultant décidera de l'accepter ou non.")
    return redirect("client_expert_detail", consultant_id=profil.pk)


# ==========================================
# Mise en contact (côté consultant)
# ==========================================

@login_required
@portal_access_required("member")
def mises_en_contact(request):
    demandes = (
        DemandeContact.objects.filter(consultant=request.user)
        .select_related("pourvoyeur__client_profile", "mission")
    )
    return render(request, "membres/contacts/liste.html", {
        "en_attente": [d for d in demandes if d.statut == "EN_ATTENTE"],
        "acceptees": [d for d in demandes if d.statut == "ACCEPTEE"],
        "historique": [d for d in demandes if d.statut in ("REFUSEE", "RETIREE")],
    })


@require_POST
@login_required
@portal_access_required("member")
def mise_en_contact_repondre(request, pk):
    demande = get_object_or_404(DemandeContact, pk=pk, consultant=request.user)
    action = request.POST.get("action")

    try:
        if action == "accepter":
            contacts.repondre(demande, accepte=True)
            messages.success(request, "Demande acceptée: le pourvoyeur d'emploi a maintenant accès à vos coordonnées et à votre CV public.")
        elif action == "refuser":
            contacts.repondre(demande, accepte=False)
            messages.info(request, "Demande refusée. Rien n'a été partagé.")
        elif action == "retirer":
            contacts.retirer_acces(demande)
            messages.info(request, "Accès retiré: ce pourvoyeur d'emploi ne voit plus vos coordonnées.")
        else:
            messages.error(request, "Action inconnue.")
            return redirect("mises_en_contact")
    except DemandeImpossible as erreur:
        messages.error(request, str(erreur))
        return redirect("mises_en_contact")

    if action in ("accepter", "refuser"):
        accepte = action == "accepter"
        Notification.objects.create(
            user=demande.pourvoyeur,
            type="CONTACT_RESPONSE",
            message=("Un consultant a accepté votre demande de mise en contact."
                     if accepte else "Un consultant a décliné votre demande de mise en contact."),
            url=reverse("client_expert_detail", args=[request.user.profil_roster.pk]),
        )
        send_mail_logged(
            "Réponse à votre demande de mise en contact - AMEE",
            (
                "Bonjour,\n\nVotre demande de mise en contact a été "
                + ("acceptée. Vous pouvez consulter les coordonnées et le CV du consultant depuis son profil :\n"
                   + absolute_url(reverse("client_expert_detail", args=[request.user.profil_roster.pk]))
                   if accepte else "déclinée par le consultant.")
                + "\n\nL'équipe AMEE"
            ),
            demande.pourvoyeur.email,
        )

    return redirect("mises_en_contact")


# ==========================================
# Interactions & Collaborations
# ==========================================

@login_required
@portal_access_required("client")
def request_contact_client(request):

    if request.method != "POST":
        return redirect("client_missions")

    mission_id = request.POST.get("mission_id")
    consultant_id = request.POST.get("consultant_id")
    message = request.POST.get("message", "")

    mission = get_object_or_404(
        Mission,
        id=mission_id,
        client=request.user
    )

    profil = get_object_or_404(
        ConsultantProfile,
        id=consultant_id,
        statut="VALIDE",
        est_disponible=True,
    )

    try:
        ContactRequest.objects.create(
            client=request.user,
            consultant=profil.user,
            mission=mission,
            message=message,
            initie_par="CLIENT",
        )
        client_profile = getattr(request.user, "client_profile", None)

        nom_affiche = (
            client_profile.nom_entreprise
            if client_profile
            else request.user.get_full_name() or request.user.email
        )

        Notification.objects.create(
            user=profil.user,
            type="NEW_SOLLICITATION",
            message=f"{nom_affiche} vous a contacté pour une mission.",
            url=reverse("sollicitations_list")
        )
 
    except IntegrityError:
        messages.warning(
            request,
            "Vous avez déjà contacté cet expert pour cette mission."
        )

    return redirect("client_mission_detail", pk=mission.id)

@login_required
@portal_access_required("client")
def client_collaborations(request):

    mission_id = request.GET.get("mission")
    statut = request.GET.get("statut")

    contacts = (
        ContactRequest.objects
        .filter(mission__client=request.user)
        .select_related("mission", "consultant", "consultant__profil_roster")
    ).order_by('statut')

    if mission_id:
        contacts = contacts.filter(mission_id=mission_id)

    if statut:
        contacts = contacts.filter(statut=statut)

    contacts = list(contacts)
    maintenant = timezone.now()
    intervalle_relance = timedelta(hours=48)
    for contact in contacts:
        contact.relance_disponible = (
            contact.date_derniere_relance is None
            or maintenant - contact.date_derniere_relance >= intervalle_relance
        )

    applications = (
        MissionApplication.objects
        .filter(
            mission__client=request.user,
        )
        .select_related("mission", "consultant", "consultant__profil_roster")
        .order_by("statut", "-cree_le")
    )
    if mission_id:
        applications = applications.filter(mission_id=mission_id)
    candidature_statut = request.GET.get("candidature_statut", "")
    if candidature_statut in {"EN_ATTENTE", "RETENU", "REFUSE", "MISSION_CLOTUREE"}:
        applications = applications.filter(statut=candidature_statut)
    applications = list(applications)
    consultant_ids = {application.consultant_id for application in applications}
    mission_ids = {application.mission_id for application in applications}
    contacts_by_pair = {
        (contact.mission_id, contact.consultant_id): contact
        for contact in ContactRequest.objects.filter(mission_id__in=mission_ids, consultant_id__in=consultant_ids)
    }
    for application in applications:
        application.contact_request = contacts_by_pair.get((application.mission_id, application.consultant_id))
    applications_by_pair = {
        (application.mission_id, application.consultant_id): application for application in applications
    }
    for contact in contacts:
        contact.application = applications_by_pair.get((contact.mission_id, contact.consultant_id))
    applications = [application for application in applications if not application.contact_request]

    demandes_directes = (
        DemandeContact.objects
        .filter(pourvoyeur=request.user)
        .select_related("consultant", "consultant__profil_roster", "mission")
        .order_by("statut", "-cree_le")
    )
    if mission_id:
        demandes_directes = demandes_directes.filter(mission_id=mission_id)
    demande_statut = request.GET.get("demande_statut", "")
    if demande_statut in {"EN_ATTENTE", "ACCEPTEE", "REFUSEE", "RETIREE"}:
        demandes_directes = demandes_directes.filter(statut=demande_statut)

    missions = request.user.missions.all().order_by("-cree_le")

    return render(
        request,
        "clients/collaborations/collaborations.html",
        {
            "contacts": contacts,
            "applications": applications,
            "demandes_directes": demandes_directes,
            "missions": missions,
            "selected_mission": mission_id,
            "selected_statut": statut,
            "selected_demande_statut": demande_statut,
            "selected_candidature_statut": candidature_statut,
        },
    )

@login_required
@portal_access_required("client")
@require_POST
def relancer_consultant(request, pk):

    contact = get_object_or_404(
        ContactRequest,
        pk=pk,
        mission__client=request.user,
    )

    # uniquement si en attente
    if contact.statut != "ENVOYE":
        messages.warning(
            request,
            "Cette demande ne peut plus être relancée."
        )
        return redirect("client_collaborations")

    # -------------------------
    # Anti spam : 48h
    # -------------------------
    if contact.date_derniere_relance:

        delta = timezone.now() - contact.date_derniere_relance
        limite = timedelta(hours=48)

        if delta < limite:

            heures_restantes = max(1, int((limite - delta).total_seconds() // 3600))

            messages.warning(
                request,
                f"Relance déjà envoyée. "
                f"Vous pourrez relancer à nouveau dans environ "
                f"{heures_restantes} h."
            )

            return redirect("client_collaborations")

    # -------------------------
    # Envoi relance
    # -------------------------
    contact.date_derniere_relance = timezone.now()
    contact.nb_relances += 1
    contact.save()

    contact.consultant.email_user(
        subject="Rappel – Demande AMEE en attente",
        message=f"""
Bonjour,

Une demande concernant la mission
« {contact.mission.titre} »
attend toujours votre réponse.

Merci de vous connecter à votre espace AMEE
pour accepter ou refuser cette collaboration.

Equipe AMEE
"""
    )

    messages.info(request, "Relance envoyée au consultant.")

    return redirect("client_collaborations")

# ==========================================
# Qualité (Feedback Client)
# ==========================================
@login_required
@portal_access_required("client")
def donner_feedback(request, pk, source):

    if source == "contact":

        contact = get_object_or_404(
            ContactRequest,
            pk=pk,
            client=request.user
        )

        if contact.statut != "MISSION_TERMINEE":
            messages.warning(
                request,
                "Le feedback est disponible uniquement après la fin de mission."
            )
            return redirect("client_collaborations")

        if hasattr(contact, "feedback"):
            messages.info(request, "Un feedback a déjà été soumis.")
            return redirect("client_collaborations")

        mission = contact.mission

    elif source == "application":

        application = get_object_or_404(
            MissionApplication,
            pk=pk,
            mission__client=request.user
        )

        if hasattr(application, "feedback"):
            messages.info(request, "Un feedback a déjà été soumis.")
            return redirect("client_collaborations")

        mission = application.mission

    if request.method == "POST":

        form = FeedbackForm(request.POST)

        if form.is_valid():

            feedback = form.save(commit=False)
            feedback.client = request.user

            if source == "contact":
                feedback.contact_request = contact
            else:
                feedback.application = application

            feedback.save()

            messages.success(request, "Merci pour votre évaluation.")
            return redirect("client_collaborations")

    else:
        form = FeedbackForm()

    return render(
        request,
        "clients/quality/feedback_form.html",
        {
            "form": form,
            "mission": mission,
        }
    )


@login_required
@portal_access_required("client")
def client_feedback_list(request):

    feedbacks = (
        Feedback.objects
        .filter(client=request.user)
        .select_related(
            "contact_request__mission",
            "contact_request__consultant",
            "application__mission",
            "application__consultant",
        )
        .order_by("-cree_le")
    )

    return render(
        request,
        "clients/quality/feedback_list.html",
        {"feedbacks": feedbacks},
    )

@login_required
@portal_access_required("client")
def client_feedback_detail(request, pk):

    feedback = get_object_or_404(
        Feedback,
        pk=pk,
        client=request.user
    )

    return render(
        request,
        "clients/quality/feedback_detail.html",
        {"feedback": feedback},
    )

# ======================================
#  Paramètres
# ======================================

@login_required
@portal_access_required("client")
def client_profile_settings(request):

    profile = request.user.client_profile

    if request.method == "POST":
        form = ClientProfileForm(request.POST,request.FILES,  instance=profile)

        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour.")
            return redirect("client_profile_settings")
    else:
        form = ClientProfileForm(instance=profile)

    return render(
        request,
        "clients/profile/settings.html",
        {"form": form},
    )

# ==========================================
# 3. ESPACE MEMBRE  / CONSULTANT
# ==========================================

@login_required
@portal_access_required("member")
def portal_dashboard(request):

    user = request.user

    adhesion = getattr(user, "membership", None)
    profil = getattr(user, "profil_roster", None)

    est_consultant_valide = bool(profil and profil.statut == "VALIDE")
    est_consultant = bool(profil and profil.est_actif_roster)

    sollicitations_recentes = (
        ContactRequest.objects
        .select_related(
                "mission",
                "client",
                "client__client_profile"
            )
        .filter(consultant=user, initie_par="CLIENT", statut="ENVOYE")
        .order_by("-cree_le")[:5]
    )

    demandes_directes_recentes = (
        DemandeContact.objects
        .select_related("pourvoyeur__client_profile", "mission")
        .filter(consultant=user, statut="EN_ATTENTE")
        .order_by("-cree_le")[:5]
    )

    nb_sollicitations_en_attente = ContactRequest.objects.filter(
        consultant=user, initie_par="CLIENT", statut="ENVOYE"
    ).count()
    nb_demandes_directes_en_attente = DemandeContact.objects.filter(
        consultant=user, statut="EN_ATTENTE"
    ).count()

    # -------------------------
    # missions publiques
    # -------------------------

    missions_publiques = Mission.objects.visibles().filter(statut="ACTIVE")[:5]

    # -------------------------
    # CMS
    # -------------------------

    ressources = Resource.objects.order_by("-cree_le")
    if not (adhesion and adhesion.est_membre_actif):
        ressources = ressources.filter(reserve_aux_membres=False)
    ressources = ressources[:3]

    aujourd_hui = timezone.localdate()
    opportunites = Opportunity.objects.filter(publie=True).filter(
        Q(date_limite__isnull=True) | Q(date_limite__gte=aujourd_hui)
    ).order_by("date_limite", "-cree_le")[:3]
    articles = Article.objects.filter(publie=True).filter(
        Q(date_publication__lte=timezone.now()) | Q(date_publication__isnull=True)
    ).order_by("-date_publication")[:3]

    context = {

        "membership": adhesion,
        "est_membre_actif": adhesion.est_membre_actif if adhesion else False,

        "profil_roster": profil,
        "est_consultant_valide": est_consultant_valide,
        "est_consultant_actif": est_consultant,

        "nb_sollicitations_en_attente": nb_sollicitations_en_attente,
        "nb_demandes_directes_en_attente": nb_demandes_directes_en_attente,

        "sollicitations_recentes": sollicitations_recentes,
        "demandes_directes_recentes": demandes_directes_recentes,
        "missions_publiques": missions_publiques,

        "derniere_ressources": ressources,
        "opportunites": opportunites,
        "articles":articles,
    }

    return render(request, "membres/dashboard.html", context)
 
# ===============
# MISSION 
# ===============

class ConsultantMissionListView(PortalAccessMixin, LoginRequiredMixin, ListView):
    access_level = "member"
    template_name = "membres/missions/liste_missions_publiques.html"
    context_object_name = "missions"

    def get_queryset(self):

        today = timezone.now().date()

        return Mission.objects.visibles()
    
class ConsultantMissionDetailView(
    PortalAccessMixin,
    LoginRequiredMixin,
    DetailView
):
    access_level = "member"
    model = Mission
    template_name = "membres/missions/detail_mission.html"
    context_object_name = "mission"

    def get_queryset(self):
        visibles = Mission.objects.visibles().values("pk")
        candidatures = Mission.objects.filter(applications__consultant=self.request.user).values("pk")
        return Mission.objects.filter(Q(pk__in=visibles) | Q(pk__in=candidatures)).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        mission = self.object

        application = MissionApplication.objects.filter(
            mission=mission,
            consultant=self.request.user
        ).first()

        context["application"] = application
        context["contact_request"] = ContactRequest.objects.filter(
            mission=mission, consultant=self.request.user
        ).first()
        context["form"] = MissionApplicationForm()

        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        mission = self.object

        # vérifier si déjà postulé
        if MissionApplication.objects.filter(
            mission=mission,
            consultant=request.user
        ).exists():
            messages.warning(request, "Vous avez déjà postulé.")
            return redirect("consultant_mission_detail", pk=mission.pk)

        form = MissionApplicationForm(request.POST, request.FILES)

        if form.is_valid():
            application = form.save(commit=False)
            application.mission = mission
            application.consultant = request.user
            Notification.objects.create(
                user=mission.client,
                type="MISSION_APPLICATION",
                message=f"{request.user.get_full_name()} a postulé à la mission « {mission.titre} »",
                url=reverse("client_mission_detail", args=[mission.id])
            )            
            application.save()

            messages.success(request, "Votre candidature a été envoyée.")
            return redirect("consultant_mission_detail", pk=mission.pk)

        # si form invalide → réafficher page avec erreurs
        context = self.get_context_data()
        context["form"] = form
        return self.render_to_response(context)

# ===============
# Profil Member
# ===============

@login_required
@portal_access_required("member")
def member_profile(request):

    consultant_profile = getattr(request.user, "profil_roster", None)
    membership = getattr(request.user, "membership", None)
    paiements = Transaction.objects.filter(
        membre=request.user,
        statut="VALIDEE",
        categorie__in=["ADHESION", "COTISATION"],
    ).order_by("-date_transaction")
    periodes = adhesion.periodes.all() if adhesion else []
   
    return render(
        request,
        "membres/profile/profile.html",
        {
            "user": request.user,
            "consultant_profile": consultant_profile,
            "membership": membership,
            "paiements": paiements,
            "periodes": periodes,
            "expiration_proche": bool(
                membership and membership.est_membre_actif and membership.date_expiration
                and membership.date_expiration <= timezone.now().date() + timedelta(days=30)
                and membership.date_expiration >= timezone.now().date()
            ),
        }
    )

@login_required
@portal_access_required("member")
def edit_profile(request):

    if request.method == "POST":
        form = MemberEditForm(request.POST, request.FILES, instance=request.user)

        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour.")
            return redirect("member_profile")

    else:
        form = MemberEditForm(instance=request.user)

    return render(
        request,
        "membres/profile/edit_profile.html",
        {"form": form}
    )

# ===============
# Roster Member
# ===============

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

# ===============
#  Membership
# ===============

@login_required
@portal_access_required("member")
def membership_detail(request):

    adhesion = getattr(request.user, "membership", None)

    paiements = Transaction.objects.filter(
        membre=request.user,
        statut="VALIDEE",
        categorie__in=["ADHESION", "COTISATION"],
    ).order_by("-date_transaction")

    statut = "INACTIF"
    expiration_proche = False

    if adhesion and adhesion.est_membre_actif:
        statut = "ACTIF"

        if adhesion.date_expiration:
            delta = adhesion.date_expiration - timezone.now().date()
            expiration_proche = delta.days <= 30

    return render(
        request,
           "membres/membership/detail.html",
        {
            "adhesion": adhesion,
            "paiements": paiements,
            "statut": statut,
            "expiration_proche": expiration_proche,
        },
    )


@login_required
@portal_access_required("member")
def resources_list(request):

    ressources = Resource.objects.all().order_by("-cree_le")

    # si ressource réservée → membre actif seulement
    if not getattr(request.user, "membership", None) or not request.user.membership.est_membre_actif:
        ressources = ressources.filter(reserve_aux_membres=False)

    return render(
        request,
        "membres/resources/list.html",
        {
            "ressources": ressources,
        },
    )



@login_required
@portal_access_required("member")
def resource_download(request, pk):

    resource = get_object_or_404(Resource, pk=pk)

    # sécurité : ressource réservée
    if resource.reserve_aux_membres:
        membership = getattr(request.user, "membership", None)
        if not membership or not membership.est_membre_actif:
            return redirect("resources_list")

    # incrémentation atomique (important)
    Resource.objects.filter(pk=resource.pk).update(
        telechargements=F("telechargements") + 1
    )

    return FileResponse(
        resource.fichier.open(),
        as_attachment=True,
        filename=resource.fichier.name.split("/")[-1]
    )



@login_required
@portal_access_required("member")
def article_list(request):

    articles = Article.objects.filter(
        publie=True
    ).order_by("-date_publication")

    selected_type = request.GET.get("type")

    if selected_type:
        articles = articles.filter(type=selected_type)

    context = {
        "articles": articles,
        "selected_type": selected_type,
        "type_choices": Article.TYPE_CHOICES,
    }

    return render(
        request,
        "membres/article/list.html",
        context,
    )


@login_required
@portal_access_required("member")
def article_detail(request, slug):

    article = get_object_or_404(
        Article,
        slug=slug,
        publie=True
    )

    # incrémentation atomique
    Article.objects.filter(pk=article.pk).update(
        lectures=F("lectures") + 1
    )

    # refresh valeur locale
    article.refresh_from_db(fields=["lectures"])

    return render(
        request,
        "membres/article/detail.html",
        {
            "article": article,
        },
    )


from django.utils import timezone

@login_required
@portal_access_required("member")
def opportunities_list(request):

    today = timezone.now().date()

    opportunities = Opportunity.objects.filter(
        publie=True,
    )

    # -----------------------
    # FILTRE STATUT
    # -----------------------
    statut = request.GET.get("statut")

    if statut == "actives":
        opportunities = opportunities.filter(
            Q(date_limite__gte=today) | Q(date_limite__isnull=True)
        )

    elif statut == "expirees":
        opportunities = opportunities.filter(
            date_limite__lt=today
        )

    # -----------------------
    # FILTRE TYPE
    # -----------------------
    selected_type = request.GET.get("type")

    if selected_type:
        opportunities = opportunities.filter(type=selected_type)

    # -----------------------
    # TRI INTELLIGENT
    # -----------------------
    opportunities = opportunities.order_by(
        "date_limite",  
        "-cree_le"
    )

    context = {
        "opportunities": opportunities,
        "selected_type": selected_type,
        "selected_statut": statut,
        "type_choices": Opportunity.TYPE_CHOICES,
    }

    return render(
        request,
        "membres/opportunities/list.html",
        context,
    )

@login_required
@portal_access_required("member")
def opportunity_detail(request, pk):

    opportunity = get_object_or_404(
        Opportunity,
        pk=pk,
        publie=True
    )

    return render(
        request,
        "membres/opportunities/detail.html",
        {
            "opportunity": opportunity,
        }
    )



##


@login_required
@portal_access_required("consultant")
def sollicitations_list(request):

    sollicitations = (
        ContactRequest.objects
        .filter(
            consultant=request.user,
            initie_par="CLIENT"
        )
        .select_related("mission", "client")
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

from django.db import models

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
            user=contact.client,
            type="CONTACT_RESPONSE",
            message=(
                f"Votre invitation pour la mission « {contact.mission.titre} » a été acceptée."
                if action == "accept"
                else f"Votre invitation pour la mission « {contact.mission.titre} » a été déclinée."
            ),
            url=reverse("client_mission_detail", args=[contact.mission.id])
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
        .select_related("mission", "client")
    )

    applications = list(
        MissionApplication.objects
        .filter(
            consultant=request.user,
        )
        .select_related("mission", "mission__client")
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


# membres/views.py


@login_required
@portal_access_required("consultant")
def mission_detail(request, pk):

    contact = get_object_or_404(
        ContactRequest.objects.select_related(
            "mission",
            "client"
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


@login_required
def notification_redirect(request, notif_id):

    notif = get_object_or_404(
        Notification,
        id=notif_id,
        user=request.user
    )

    notif.is_read = True
    notif.save(update_fields=["is_read"])

    if notif.url:
        return redirect(notif.url)

    return redirect("portal_dashboard")


class ReinitialisationLimitee(auth_views.PasswordResetView):
    """Demande de réinitialisation du mot de passe, avec les limites anti-abus des autres formulaires.

    Au-delà des limites (par adresse IP et par email), la réponse reste la même mais aucun email
    ne part: on ne révèle ni les limites ni l'existence du compte.
    """

    def form_valid(self, form):
        email = form.cleaned_data["email"].strip().lower()
        ip = antiabus.ip_client(self.request)
        fenetre_ip = antiabus.limite_atteinte("reinitialisation", ip, settings.ANTIABUS_MAX_PAR_IP_HEURE * 2, timedelta(hours=1))
        fenetre_email = antiabus.limite_atteinte("reinitialisation", email, settings.ANTIABUS_MAX_PAR_EMAIL_JOUR, timedelta(days=1))

        antiabus.noter("reinitialisation", ip)
        antiabus.noter("reinitialisation", email)

        if fenetre_ip or fenetre_email:
            antiabus.journaliser_blocage(self.request, "reinitialisation", "trop de demandes")
            return redirect(self.get_success_url())
        return super().form_valid(form)
