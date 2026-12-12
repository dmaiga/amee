"""Vues du tableau de bord et du profil membre-consultant."""
"""Vues du portail membre-consultant et contenus réservés."""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.forms import PasswordResetForm
from django.template import loader
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.generic import DetailView, ListView

from amee import antiabus
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from cms.models import Article, Opportunity, Resource
from interactions.models import ContactRequest, DemandeContact
from missions.forms import MissionApplicationForm
from quality_control.restrictions import MESSAGE_COMPTE_RESTREINT, compte_restreint
from missions.models import Mission, MissionApplication
from portals.mixins import PortalAccessMixin
from portals.models import Notification
from memberships.forms import MemberEditForm
from tresorerie.models import Transaction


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
                "pourvoyeur",
                "pourvoyeur__pourvoyeur_profile"
            )
        .filter(consultant=user, initie_par="POURVOYEUR", statut="ENVOYE")
        .order_by("-cree_le")[:5]
    )

    demandes_directes_recentes = (
        DemandeContact.objects
        .select_related("demandeur__pourvoyeur_profile", "mission")
        .filter(destinataire=user, statut="EN_ATTENTE")
        .order_by("-cree_le")[:5]
    )

    nb_sollicitations_en_attente = ContactRequest.objects.filter(
        consultant=user, initie_par="POURVOYEUR", statut="ENVOYE"
    ).count()
    nb_demandes_directes_en_attente = DemandeContact.objects.filter(
        destinataire=user, statut="EN_ATTENTE"
    ).count()

    # -------------------------
    # missions publiques
    # -------------------------

    missions_publiques = list(Mission.objects.visibles_pour(user).filter(statut="ACTIVE").select_related("pourvoyeur__pourvoyeur_profile")[:5])
    from missions.models import MissionApplication
    candidatures = dict(MissionApplication.objects.filter(
        consultant=user, mission__in=missions_publiques).values_list("mission_id", "statut"))
    for mission in missions_publiques:
        mission.ma_candidature = candidatures.get(mission.pk)

    # -------------------------
    # CMS
    # -------------------------

    ressources = Resource.objects.visibles().order_by("-cree_le")
    if not (adhesion and adhesion.est_membre_actif):
        ressources = ressources.filter(reserve_aux_membres=False)
    ressources = ressources[:3]

    aujourd_hui = timezone.localdate()
    opportunites = Opportunity.objects.visibles().filter(
        Q(date_limite__isnull=True) | Q(date_limite__gte=aujourd_hui)
    ).order_by("date_limite", "-cree_le")[:3]
    articles = Article.objects.visibles().order_by("-date_publication")[:3]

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

class ConsultantMissionListView(PortalAccessMixin, LoginRequiredMixin, ListView):
    access_level = "member"
    template_name = "membres/missions/liste_missions_publiques.html"
    context_object_name = "missions"
    paginate_by = 25
    CANDIDATURES = {"aucune": "Pas encore candidatée", "EN_ATTENTE": "En attente", "RETENU": "Retenue", "REFUSE": "Refusée"}
    TRIS = {"echeance": "Date limite la plus proche", "recent": "Publication la plus récente", "titre": "Titre, A à Z"}

    def _de_base(self):
        from django.db.models import OuterRef, Subquery
        ma = MissionApplication.objects.filter(mission=OuterRef("pk"), consultant=self.request.user).values("statut")[:1]
        return (Mission.objects.visibles_pour(self.request.user)
                .select_related("pourvoyeur__pourvoyeur_profile").annotate(ma_candidature=Subquery(ma)))

    def get_queryset(self):
        from django.db.models import F
        from portals.listes import choix
        requete = self.request
        qs = self._de_base()
        q = requete.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(titre__icontains=q) | Q(localisation__icontains=q)
                           | Q(pourvoyeur__pourvoyeur_profile__nom_entreprise__icontains=q))
        domaine = requete.GET.get("domaine", "").strip()
        if domaine:
            qs = qs.filter(domaine=domaine)
        candidature = choix(requete, "candidature", self.CANDIDATURES)
        if candidature == "aucune":
            qs = qs.filter(ma_candidature__isnull=True)
        elif candidature:
            qs = qs.filter(ma_candidature=candidature)
        tri = choix(requete, "tri", self.TRIS, "echeance")
        if tri == "echeance":
            return qs.order_by(F("date_fin").asc(nulls_last=True), "-cree_le")
        return qs.order_by("-cree_le" if tri == "recent" else "titre")

    def get_context_data(self, **kwargs):
        from portals.listes import choix, puces
        context = super().get_context_data(**kwargs)
        requete = self.request
        profil = getattr(requete.user, "profil_roster", None)
        context["peut_candidater"] = bool(profil and profil.statut == "VALIDE")
        context["domaines"] = sorted(set(Mission.objects.visibles_pour(requete.user).values_list("domaine", flat=True)))
        context["total"] = Mission.objects.visibles_pour(requete.user).count()
        context["candidatures"] = self.CANDIDATURES
        context["tris"] = list(self.TRIS.items())
        context["tri"] = choix(requete, "tri", self.TRIS, "echeance")
        context["puces"] = puces(requete, [
            ("q", "Recherche", None), ("domaine", "Secteur", None),
            ("candidature", "Ma candidature", lambda v: self.CANDIDATURES.get(v)),
        ])
        context["reinitialiser"] = requete.path
        return context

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
        visibles = Mission.objects.visibles_pour(self.request.user).values("pk")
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

        if compte_restreint(request.user):
            messages.error(request, MESSAGE_COMPTE_RESTREINT)
            return redirect("consultant_mission_detail", pk=mission.pk)

        # Le membre non consultant consulte l'appel en lecture seule : seul un consultant validé candidate.
        profil = getattr(request.user, "profil_roster", None)
        if not profil or profil.statut != "VALIDE":
            messages.error(request, "Seuls les consultants validés peuvent candidater à un appel à mission.")
            return redirect("consultant_mission_detail", pk=mission.pk)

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
                user=mission.pourvoyeur,
                type="MISSION_APPLICATION",
                message=f"{request.user.get_full_name()} a postulé à l'appel à mission « {mission.titre} »",
                url=reverse("pourvoyeur_mission_detail", args=[mission.id])
            )            
            application.save()

            messages.success(request, "Votre candidature a été envoyée.")
            return redirect("consultant_mission_detail", pk=mission.pk)

        # si form invalide → réafficher page avec erreurs
        context = self.get_context_data()
        context["form"] = form
        return self.render_to_response(context)

@login_required
@portal_access_required("espace")
def member_profile(request):

    consultant_profile = getattr(request.user, "profil_roster", None)
    membership = getattr(request.user, "membership", None)
    paiements = Transaction.objects.filter(
        membre=request.user,
        statut="VALIDEE",
        categorie__in=["ADHESION", "COTISATION"],
    ).order_by("-date_transaction")
    periodes = membership.periodes.all() if membership else []
   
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
            "completude": completude_profil(request.user, consultant_profile),
        }
    )


def completude_profil(user, profil):
    """Éléments qui rendent un profil consultant convaincant : (renseignés, total, manquants avec lien pour compléter).

    Seulement pour un consultant ayant un dossier ; `None` sinon."""
    if profil is None:
        return None
    from django.urls import reverse
    dossier = reverse("roster_profile")
    elements = [
        ("Photo", bool(user.photo), reverse("edit_profile")),
        ("Titre professionnel", bool(profil.titre_professionnel), dossier),
        ("Résumé de votre parcours", bool(profil.resume_public), dossier),
        ("Secteurs d'intervention", bool(profil.secteurs_pour_pourvoyeurs), dossier),
        ("Zones d'intervention", bool(profil.zones_pour_pourvoyeurs), dossier),
        ("Langues", bool(profil.langues), dossier),
        ("Années d'expérience", profil.annees_experience_ees is not None, dossier),
        ("Profil LinkedIn", bool(profil.lien_linkedin), dossier),
        ("CV partageable", bool(profil.cv_public), dossier),
    ]
    renseignes = sum(1 for _, ok, _ in elements if ok)
    return {"renseignes": renseignes, "total": len(elements), "pourcentage": round(100 * renseignes / len(elements)),
            "manquants": [{"libelle": nom, "lien": lien} for nom, ok, lien in elements if not ok]}

@login_required
@portal_access_required("espace")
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

@login_required
@portal_access_required("espace")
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

class FormulaireReinitialisation(PasswordResetForm):
    """Même formulaire que Django, mais l'envoi passe par `courrier.envoyer` (canal immédiat, jamais en base)."""

    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email,
                  html_email_template_name=None):
        sujet = "".join(loader.render_to_string(subject_template_name, context).splitlines())
        corps = loader.render_to_string(email_template_name, context)
        envoyer(TypeCourrier.REINITIALISATION_MOT_DE_PASSE, to_email, sujet, corps, utilisateur=context.get("user"))


class ReinitialisationLimitee(auth_views.PasswordResetView):
    """Demande de réinitialisation du mot de passe, avec les limites anti-abus des autres formulaires.

    Au-delà des limites (par adresse IP et par email), la réponse reste la même mais aucun email
    ne part: on ne révèle ni les limites ni l'existence du compte.
    """

    form_class = FormulaireReinitialisation
    email_template_name = "auth/password_reset_email.txt"
    subject_template_name = "auth/password_reset_subject.txt"
    extra_email_context = {"jours": settings.PASSWORD_RESET_TIMEOUT // 86400}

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



@login_required
@portal_access_required("member")
def profil_visibilite(request):
    """Passe le profil en privé ou le rend visible (réversible, sans pénalité)."""
    if request.method != "POST":
        return redirect("portal_dashboard")
    from accounts.visibilite import definir_visibilite
    visible = request.POST.get("visible") == "1"
    definir_visibilite(request.user, visible)
    messages.success(request, "Votre profil est de nouveau visible." if visible else "Votre profil est maintenant privé.")
    return redirect("portal_dashboard")
