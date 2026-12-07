"""Vues client liées aux missions et aux candidatures."""
"""Vues du parcours client : missions, experts, contacts et collaborations."""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Exists, OuterRef
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView

from accounts.models import User
from cms.models import Article
from interactions.models import ContactRequest, DemandeContact
from missions.forms import MissionCreateForm
from missions.models import Mission, MissionApplication, MissionDocument
from portals.mixins import PortalAccessMixin
from portals.models import Notification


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

