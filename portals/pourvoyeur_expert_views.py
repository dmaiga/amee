"""Vues pourvoyeur de recherche et détail des experts."""
"""Vues du parcours pourvoyeur : appels à mission, consultants, invitations et missions."""

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Exists, OuterRef, Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views.generic import DetailView, ListView

from amee.mailing import absolute_url, salutation
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from interactions import services as contacts
from interactions.models import ContactRequest
from interactions.services import (
    DemandeImpossible, acces_contact_annotation, derniere_demande, reprise_possible_le, utilisateurs_bloques_ids,
)
from portals.mixins import PortalAccessMixin
from portals.models import Notification
from roster.models import ConsultantProfile, SecteurActivite
from quality_control.restrictions import compte_restreint, MESSAGE_COMPTE_RESTREINT


def historique_collaboration(pourvoyeur, consultant):
    """Missions confirmées ou terminées entre ce pourvoyeur et ce consultant, la plus récente d'abord."""
    contacts = (ContactRequest.objects
                .filter(mission__pourvoyeur=pourvoyeur, consultant=consultant,
                        statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"])
                .select_related("mission", "feedback").order_by("-cree_le"))
    return [{"mission": c.mission, "termine": c.statut == "MISSION_TERMINEE", "date": c.cree_le,
             "note": c.feedback.note if hasattr(c, "feedback") else None} for c in contacts]


class ExpertListView(PortalAccessMixin,LoginRequiredMixin, ListView):
    
    access_level = "pourvoyeur"
    template_name = "pourvoyeurs/experts/liste_experts.html"
    context_object_name = "experts"
    paginate_by = 25

    def get_queryset(self):

        pourvoyeur = self.request.user

        collaborations = ContactRequest.objects.filter(
            mission__pourvoyeur=pourvoyeur,
            consultant=OuterRef("user"),
            statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"],
        )

        queryset = (
            ConsultantProfile.visibles()
            .select_related("user")
            .prefetch_related("secteurs_structures__secteur", "zones_structurees__zone")
            .annotate(
                deja_collabore=Exists(collaborations),
                acces_contact=acces_contact_annotation(pourvoyeur),
            )
            .exclude(user_id__in=utilisateurs_bloques_ids(pourvoyeur))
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

        consultant_id = self.request.GET.get("consultant", "")
        if consultant_id.isdecimal():
            queryset = queryset.filter(pk=consultant_id)

        recherche = self.request.GET.get("q", "").strip()
        if recherche:
            queryset = queryset.filter(
                Q(titre_professionnel__icontains=recherche)
                | Q(resume_public__icontains=recherche)
                | Q(domaines_expertise__icontains=recherche)
                | Q(domaines_autres__icontains=recherche)
                | Q(secteurs_autres__icontains=recherche)
                | Q(zones_autres__icontains=recherche)
                | Q(expertises_structurees__partage_pourvoyeur=True,
                    expertises_structurees__expertise__libelle__icontains=recherche)
                | Q(expertises_structurees__partage_pourvoyeur=True,
                    expertises_structurees__precision_libre__icontains=recherche)
                | Q(secteurs_structures__partage_pourvoyeur=True,
                    secteurs_structures__secteur__libelle__icontains=recherche)
            ).distinct()

        secteur = self.request.GET.get("secteur", "").strip()
        if secteur:
            queryset = queryset.filter(
                secteurs_structures__partage_pourvoyeur=True,
                secteurs_structures__secteur__code=secteur,
            ).distinct()

        zone = self.request.GET.get("zone", "").strip()
        if zone:
            queryset = queryset.filter(
                zones_structurees__partage_pourvoyeur=True, zones_structurees__zone__code=zone).distinct()

        niveau = self.request.GET.get("niveau", "").strip()
        if niveau in dict(ConsultantProfile._meta.get_field("niveau_seniorite").choices):
            queryset = queryset.filter(niveau_seniorite=niveau)

        if self.request.GET.get("recommandes") == "1":
            queryset = queryset.filter(recommande_amee=True)

        localisation = self.request.GET.get("localisation")

        if localisation:
            queryset = queryset.filter(
                Q(user__pays_residence__icontains=localisation)
                | Q(
                    zones_structurees__partage_pourvoyeur=True,
                    zones_structurees__zone__libelle__icontains=localisation,
                )
                | Q(zones_autres__icontains=localisation)
                | Q(zones_structurees__isnull=True, experience_geographique__icontains=localisation)
            ).distinct()

        tri = self.request.GET.get("tri", "")
        if tri == "experience":
            queryset = queryset.order_by("-annees_experience_ees", "-date_validation")
        elif tri == "nom":
            queryset = queryset.order_by("user__last_name", "user__first_name")
        elif tri == "recommandes" or not tri:
            queryset = queryset.order_by("-recommande_amee", "-deja_collabore", "-date_validation")
        return queryset

    def get_context_data(self, **kwargs):
        from portals.listes import puces
        from roster.models import ZoneGeographique

        context = super().get_context_data(**kwargs)
        requete = self.request
        context["zones_catalogue"] = ZoneGeographique.objects.filter(est_actif=True).order_by("ordre", "libelle")
        context["niveaux"] = ConsultantProfile._meta.get_field("niveau_seniorite").choices
        context["tris"] = (("recommandes", "Recommandés d'abord"), ("experience", "Plus d'expérience"), ("nom", "Nom, A à Z"))
        context["tri"] = requete.GET.get("tri") or "recommandes"
        context["total_visibles"] = ConsultantProfile.visibles().exclude(
            user_id__in=utilisateurs_bloques_ids(requete.user)).count()
        secteurs = {t.code: t.libelle for t in SecteurActivite.objects.filter(est_actif=True)}
        zones = {z.code: z.libelle for z in context["zones_catalogue"]}
        consultants = {str(p.pk): p.user.get_full_name() for p in ConsultantProfile.visibles().select_related("user")}
        niveaux = dict(context["niveaux"])
        context["puces"] = puces(requete, [
            ("q", "Mot-clé", None),
            ("consultant", "Consultant", lambda v: consultants.get(v)),
            ("secteur", "Secteur", lambda v: secteurs.get(v)),
            ("zone", "Zone", lambda v: zones.get(v)),
            ("niveau", "Niveau", lambda v: niveaux.get(v)),
            ("recommandes", "Recommandés", lambda v: "Seulement" if v == "1" else None),
        ])
        context["reinitialiser"] = requete.path
        context["total_visibles_texte"] = str(context["total_visibles"])
        context["secteurs_catalogue"] = SecteurActivite.objects.filter(est_actif=True).order_by("ordre", "libelle")
        context["consultants_choix"] = (ConsultantProfile.visibles().select_related("user")
            .exclude(user_id__in=utilisateurs_bloques_ids(self.request.user))
            .order_by("user__last_name", "user__first_name"))
        secteur_code = self.request.GET.get("secteur", "").strip()
        context["secteur_selectionne"] = SecteurActivite.objects.filter(
            code=secteur_code, est_actif=True
        ).first() if secteur_code else None
        context["nombre_experts"] = self.object_list.count()
        context["filtres_actifs"] = [
            valeur for valeur in (
                self.request.GET.get("q", "").strip(),
                self.request.GET.get("consultant", "").strip(),
                self.request.GET.get("secteur", "").strip(),
                self.request.GET.get("localisation", "").strip(),
            ) if valeur
        ]
        return context

class PourvoyeurExpertDetailView(PortalAccessMixin,LoginRequiredMixin, DetailView):
    
    access_level = "pourvoyeur"
    template_name = "pourvoyeurs/experts/detail_expert.html"
    context_object_name = "expert"
    model = ConsultantProfile
    pk_url_kwarg = "consultant_id"

    def get_queryset(self):

        pourvoyeur = self.request.user

        collaborations = ContactRequest.objects.filter(
            mission__pourvoyeur=pourvoyeur,
            consultant=OuterRef("user"),
            statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"],
        )

        return (
            ConsultantProfile.publies()
            .select_related("user")
            .prefetch_related("secteurs_structures__secteur", "zones_structurees__zone")
            .annotate(
                deja_collabore=Exists(collaborations),
                acces_contact=acces_contact_annotation(pourvoyeur),
            )
            .filter(Q(user__profil_prive=False) | Q(acces_contact=True))  # un profil privé reste ouvert à son registre
            .exclude(user_id__in=utilisateurs_bloques_ids(pourvoyeur))
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        expert_user = self.object.user

        context["missions_pourvoyeur"] = (
            self.request.user.missions
            .filter(statut="ACTIVE")
            .order_by("-cree_le")
        )

        context["demande_contact"] = derniere_demande(self.request.user, expert_user)
        context["reprise_le"] = reprise_possible_le(self.request.user, expert_user)

        context["historique"] = historique_collaboration(self.request.user, expert_user)
        context["nb_collaborations"] = len(context["historique"])

        return context

@login_required
@portal_access_required("pourvoyeur")
def demander_mise_en_contact(request, consultant_id):
    """Le pourvoyeur d'emploi demande à entrer en contact avec un consultant du roster."""

    profil = get_object_or_404(ConsultantProfile.visibles(), pk=consultant_id)

    if request.method != "POST":
        return redirect("pourvoyeur_expert_detail", consultant_id=profil.pk)

    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_expert_detail", consultant_id=profil.pk)

    mission = None
    mission_id = request.POST.get("mission")
    if mission_id:
        mission = request.user.missions.filter(pk=mission_id).first()

    try:
        contacts.creer_demande(
            request.user, profil.user, message=request.POST.get("message", ""), mission=mission
        )
    except DemandeImpossible as erreur:
        messages.error(request, str(erreur))
        return redirect("pourvoyeur_expert_detail", consultant_id=profil.pk)

    organisme = getattr(getattr(request.user, "pourvoyeur_profile", None), "nom_entreprise", "") or request.user.email
    lien = reverse("mises_en_contact")
    Notification.objects.create(
        user=profil.user,
        type="NEW_SOLLICITATION",
        message=f"{organisme} souhaite entrer en relation avec vous.",
        url=lien,
    )
    envoyer(
        TypeCourrier.MISE_EN_RELATION_DEMANDEE,
        profil.user.email,
        "Une demande de mise en relation vous attend - AMEE",
        (
            f"{salutation(profil.user.first_name)}\n\n{organisme} souhaite entrer en relation avec vous via la plateforme de l'AMEE.\n"
            f"Vous décidez de l'accepter ou de la refuser; rien n'est partagé avant votre réponse.\n\n"
            f"Répondre : {absolute_url(lien)}\n\nL'équipe AMEE"
        ),
        utilisateur=profil.user,
    )

    messages.success(request, "Votre demande a été envoyée. Le consultant décidera de l'accepter ou non.")
    return redirect("pourvoyeur_expert_detail", consultant_id=profil.pk)

