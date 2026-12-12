"""Vues pourvoyeur liées aux appels à mission et aux candidatures."""
"""Vues du parcours pourvoyeur : appels à mission, consultants, invitations et missions."""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.db.models import Count, Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import CreateView, DetailView, ListView

from accounts.models import User
from interactions.models import ContactRequest, DemandeContact
from missions.forms import MissionCreateForm
from quality_control.sanctions import sanction_active
from quality_control.restrictions import MESSAGE_COMPTE_RESTREINT, compte_restreint
from missions.services import PartageImpossible, consultants_partageables, partager, retirer_partage
from missions.models import Mission, MissionApplication, MissionDocument
from portals.mixins import PortalAccessMixin
from portals.models import Notification


@login_required
@portal_access_required("pourvoyeur")
def pourvoyeur_dashboard(request):

    missions = (Mission.objects.filter(pourvoyeur=request.user)
                .annotate(nb_candidatures=Count("applications", distinct=True),
                          nb_candidatures_a_examiner=Count(
                              "applications", filter=Q(applications__statut="EN_ATTENTE"), distinct=True))
                .order_by("-cree_le"))

    appels_ouverts = missions.filter(statut="ACTIVE").count()
    missions_en_cours = ContactRequest.objects.filter(
        mission__pourvoyeur=request.user, statut="MISSION_CONFIRME"
    ).count()
    reponses = Notification.objects.filter(user=request.user, type="CONTACT_RESPONSE", is_read=False)
    reponses_invitations = reponses.filter(url__startswith="/portals/pourvoyeur/missions/detail/").count()
    reponses_mises_en_relation = reponses.filter(url__startswith="/portals/pourvoyeur/experts/").count()

    feedbacks_en_attente = ContactRequest.objects.filter(
        mission__pourvoyeur=request.user,
        statut="MISSION_TERMINEE",
        feedback__isnull=True
    ).count()

    candidatures_a_traiter = MissionApplication.objects.filter(
        mission__pourvoyeur=request.user,
        statut="EN_ATTENTE",
    ).count()
    demandes_directes_en_attente = DemandeContact.objects.filter(
        demandeur=request.user,
        statut="EN_ATTENTE",
    ).count()
    missions_recentes = (ContactRequest.objects.filter(
        mission__pourvoyeur=request.user, statut="MISSION_CONFIRME"
    ).select_related("mission", "consultant").order_by("-cree_le")[:3])

    return render(
        request,
        "pourvoyeurs/dashboard.html",
        {
            "appels_ouverts": appels_ouverts,
            "missions_en_cours": missions_en_cours,
            "reponses_invitations": reponses_invitations,
            "reponses_mises_en_relation": reponses_mises_en_relation,
            "feedbacks_en_attente": feedbacks_en_attente,
            "candidatures_a_traiter": candidatures_a_traiter,
            "demandes_directes_en_attente": demandes_directes_en_attente,
            "appels_recents": missions[:3],
            "missions_recentes": missions_recentes,
            "sanction": sanction_active(request.user),
        },
    )

class PourvoyeurMissionCreateView(PortalAccessMixin,LoginRequiredMixin, CreateView):
  
    access_level = "pourvoyeur"
    model = Mission
    form_class = MissionCreateForm
    template_name = "pourvoyeurs/missions/create_mission.html"

    def dispatch(self, request, *args, **kwargs):
        if compte_restreint(request.user):
            messages.error(request, MESSAGE_COMPTE_RESTREINT)
            return redirect("pourvoyeur-dashboard")
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["pourvoyeur"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.pourvoyeur = self.request.user
        form.instance.publie_le = timezone.now()
        response = super().form_valid(form)
        mission = self.object

        if mission.type_publication == "PUBLIQUE":
            consultants = User.objects.filter(
                role="CONSULTANT",
                profil_roster__statut="VALIDE",
                profil_prive=False,  # un profil privé ne reçoit pas de mission
            )
            for consultant in consultants:
                Notification.objects.create(
                    user=consultant,
                    type="MISSION_PUBLIQUE",
                    message=f"Nouvel appel à mission publié : {mission.titre}",
                    url=reverse("consultant_mission_list")
                )
        else:
            designes = form.cleaned_data.get("consultants_designes") or []
            try:
                partager(mission, designes)
            except PartageImpossible as erreur:
                messages.error(self.request, str(erreur))
        return response

    def get_success_url(self):
        return reverse(
            "pourvoyeur_mission_detail",
            kwargs={"pk": self.object.id},
        )

@login_required
@portal_access_required("pourvoyeur")
@require_POST
def mission_partager(request, pk):
    mission = get_object_or_404(Mission, pk=pk, pourvoyeur=request.user)
    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_mission_detail", pk=pk)
    ids = [i for i in request.POST.getlist("consultants") if i.isdecimal()]
    consultants = list(User.objects.filter(pk__in=ids))
    if not consultants:
        messages.info(request, "Choisissez au moins un consultant.")
        return redirect("pourvoyeur_mission_detail", pk=pk)
    try:
        ajoutes = partager(mission, consultants)
    except PartageImpossible as erreur:
        messages.error(request, str(erreur))
    else:
        messages.success(request, f"Appel à mission partagé avec {len(ajoutes)} consultant(s).")
    return redirect("pourvoyeur_mission_detail", pk=pk)


@login_required
@portal_access_required("pourvoyeur")
@require_POST
def mission_retirer_partage(request, pk, consultant_id):
    mission = get_object_or_404(Mission, pk=pk, pourvoyeur=request.user)
    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_mission_detail", pk=pk)
    if retirer_partage(mission, get_object_or_404(User, pk=consultant_id)):
        messages.success(request, "Le consultant ne voit plus cet appel à mission.")
    return redirect("pourvoyeur_mission_detail", pk=pk)


@login_required
@portal_access_required("pourvoyeur")
@require_POST
def mission_close(request, pk):

    mission = get_object_or_404(
        Mission,
        pk=pk,
        pourvoyeur=request.user
    )

    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_mission_detail", pk=pk)

    if mission.statut == "TERMINEE":
        messages.info(request, "Cet appel à mission est déjà clôturé.")
        return redirect("pourvoyeur_mission_detail", pk=pk)

    with transaction.atomic():
        from workflow.transitions import transition_status
        transition_status(mission, "TERMINEE", actor=request.user, reason="Clôture par le pourvoyeur")
        for contact in mission.contacts.filter(statut="MISSION_CONFIRME"):
            contact.terminer(par=request.user)
        for contact in mission.contacts.filter(statut="ENVOYE"):
            transition_status(contact, "SANS_SUITE", actor=request.user, reason="Mission clôturée")
        for application in mission.applications.filter(statut="EN_ATTENTE"):
            transition_status(application, "MISSION_CLOTUREE", actor=request.user, reason="Mission clôturée sans décision")

    messages.success(request, "Appel à mission clôturé.")

    return redirect("pourvoyeur_mission_detail", pk=pk)

class PourvoyeurMissionListView(PortalAccessMixin, LoginRequiredMixin, ListView):

    access_level = "pourvoyeur"
    template_name = "pourvoyeurs/missions/liste_missions.html"
    context_object_name = "missions"
    paginate_by = 25
    STATUTS = {"ouvert": "ACTIVE", "cloture": "TERMINEE", "brouillon": "BROUILLON", "annule": "ANNULEE"}
    LIBELLES_STATUT = {"ouvert": "Ouvert", "cloture": "Clôturé", "brouillon": "Brouillon", "annule": "Annulé"}
    TYPES = {"public": "PUBLIQUE", "prive": "PRIVEE"}
    TRIS = {"recent": "-cree_le", "ancien": "cree_le", "titre": "titre"}

    def _de_base(self):
        return (
            Mission.objects
            .filter(pourvoyeur=self.request.user)
            .annotate(
                nb_contacts=Count("contacts", distinct=True),
                nb_applications=Count("applications", distinct=True),
                nb_candidatures_attente=Count("applications", filter=Q(applications__statut="EN_ATTENTE"), distinct=True),
            )
        )

    def get_queryset(self):
        from portals.listes import choix
        requete = self.request
        queryset = self._de_base()
        q = requete.GET.get("q", "").strip()
        if q:
            queryset = queryset.filter(titre__icontains=q)
        statut = choix(requete, "statut", self.STATUTS)
        if statut:
            queryset = queryset.filter(statut=self.STATUTS[statut])
        type_ = choix(requete, "type", self.TYPES)
        if type_:
            queryset = queryset.filter(type_publication=self.TYPES[type_])
        domaine = requete.GET.get("domaine", "").strip()
        if domaine:
            queryset = queryset.filter(domaine=domaine)
        return queryset.order_by(self.TRIS[choix(requete, "tri", self.TRIS, "recent")])

    def get_context_data(self, **kwargs):
        from portals.listes import adresse_sans, choix, puces

        context = super().get_context_data(**kwargs)
        requete = self.request
        tous = self._de_base()
        context["total"] = tous.count()
        context["a_traiter"] = MissionApplication.objects.filter(
            mission__pourvoyeur=requete.user, mission__statut="ACTIVE", statut="EN_ATTENTE").count()
        context["domaines"] = list(
            Mission.objects.filter(pourvoyeur=requete.user).order_by("domaine").values_list("domaine", flat=True).distinct())
        context["statuts"] = self.LIBELLES_STATUT
        context["tri"] = choix(requete, "tri", self.TRIS, "recent")
        context["puces"] = puces(requete, [
            ("q", "Recherche", None),
            ("statut", "Statut", lambda v: self.LIBELLES_STATUT.get(v)),
            ("type", "Type", lambda v: {"public": "Public", "prive": "Privé"}.get(v)),
            ("domaine", "Domaine", None),
        ])
        context["reinitialiser"] = requete.path
        context["adresse_a_traiter"] = requete.path
        return context

class PourvoyeurMissionDetailView(PortalAccessMixin,LoginRequiredMixin, DetailView):
   
    access_level = "pourvoyeur"
    template_name = "pourvoyeurs/missions/detail_mission.html"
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
            application.invitation = contacts_by_consultant.get(application.consultant_id)
        today = timezone.now().date()

        date_limite_cloture = None
        mission_en_retard = False

        if mission.date_fin:
            date_limite_cloture = mission.date_fin + timedelta(days=1)

            if today > date_limite_cloture and mission.statut != "TERMINEE":
                mission_en_retard = True

        if mission.type_publication == "PRIVEE":
            partages = list(mission.partages.select_related("consultant"))
            deja = {p.consultant_id for p in partages}
            context["partages"] = partages
            context["partageables"] = [
                c for c in consultants_partageables(self.request.user) if c.pk not in deja
            ]

        context["onglet"] = self.request.GET.get("onglet") if self.request.GET.get("onglet") in (
            "attente", "retenus", "refuses", "clotures") else "attente"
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
            .filter(pourvoyeur=self.request.user)
            .prefetch_related(
                "documents",

                "contacts__consultant__profil_roster"
            )
        )

@login_required
@portal_access_required("pourvoyeur")
def detail_postulation_consultant(request, pk):
    from portals.pourvoyeur_expert_views import historique_collaboration

    application = get_object_or_404(
        MissionApplication.objects.select_related("consultant"),
        pk=pk,
        mission__pourvoyeur=request.user
    )

    return render(
        request,
        "pourvoyeurs/missions/detail_postulation_consultant.html",
        {
            "application": application,
            "consultant": application.consultant,
            "mission": application.mission,
            "historique": historique_collaboration(request.user, application.consultant),
        }
    )

@login_required
@portal_access_required("pourvoyeur")
def mission_add_document(request, mission_id):

    mission = get_object_or_404(
        Mission,
        id=mission_id,
        pourvoyeur=request.user
    )

    if request.method == "POST" and compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_mission_detail", pk=mission.id)

    if request.method == "POST" and not request.FILES.get("fichier"):
        messages.error(request, "Choisissez un fichier à joindre.")
    elif request.method == "POST":
        from django.core.exceptions import ValidationError

        type_document = request.POST.get("type_document", "AUTRE")
        if type_document not in dict(MissionDocument.TYPE_DOC):
            type_document = "AUTRE"
        from django.db import transaction
        from amee import uploads

        fichier = request.FILES["fichier"]
        try:
            uploads.validate_upload(fichier, uploads.OFFICE)
            fichier.seek(0)
            with transaction.atomic():
                MissionDocument.objects.create(
                    mission=mission,
                    fichier=fichier,
                    nom=request.POST.get("nom") or fichier.name,
                    type_document=type_document,
                    upload_par=request.user,
                )
            messages.success(request, "Document ajouté à l'appel.")
        except ValidationError as erreur:
            messages.error(request, " ".join(erreur.messages))

    return redirect("pourvoyeur_mission_detail", pk=mission.id)

@login_required
@portal_access_required("pourvoyeur")
@require_POST
def application_update_status(request, pk, action):

    application = get_object_or_404(
        MissionApplication,
        pk=pk,
        mission__pourvoyeur=request.user
    )

    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_mission_detail", pk=application.mission.pk)

    if action not in {"retenu", "refuse"} or application.statut != "EN_ATTENTE":
        messages.info(request, "Cette candidature a déjà reçu une décision.")
        return redirect("pourvoyeur_mission_detail", pk=application.mission.pk)
    if action == "retenu" and application.mission.statut != "ACTIVE":
        messages.error(request, "Cet appel à mission n’est plus actif; la candidature ne peut pas être retenue.")
        return redirect("pourvoyeur_mission_detail", pk=application.mission.pk)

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
                    "pourvoyeur": application.mission.pourvoyeur,
                    "initie_par": "POURVOYEUR",
                    "message": "Votre candidature a été retenue. Veuillez répondre à cette invitation.",
                    "application": application,
                },
            )
            if created:
                Notification.objects.create(
                    user=application.consultant,
                    type="NEW_SOLLICITATION",
                    message=f"Votre candidature a été retenue. Une invitation vous attend pour l'appel à mission « {application.mission.titre} ».",
                    url=reverse("consultant_sollicitation_detail", args=[contact.pk]),
                )
        else:
            Notification.objects.create(
                user=application.consultant,
                type="MISSION_APPLICATION",
                message=f"Votre candidature à l'appel à mission « {application.mission.titre} » n’a pas été retenue.",
                url=reverse("consultant_mission_detail", args=[application.mission.id]),
            )

    messages.success(request, "La décision a été enregistrée.")

    return redirect("pourvoyeur_mission_detail", pk=application.mission.pk) 

