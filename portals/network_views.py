"""Réseau de contacts: consultants entre eux (mise en relation) et blocage d'un utilisateur."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from django.views.generic import ListView

from accounts.models import User
from amee.mailing import absolute_url, salutation
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from interactions import services as contacts
from interactions.models import Blocage, DemandeContact
from interactions.services import DemandeImpossible
from portals.decorators import portal_access_required
from portals.mixins import PortalAccessMixin
from portals.models import Notification
from roster.models import ConsultantProfile

RETOURS_AUTORISES = {
    "mises_en_contact": "mises_en_contact",
    "reseau": "reseau_consultants",
    "pourvoyeur_experts": "pourvoyeur_experts",
    "bloques_membre": "bloques_membre",
    "bloques_pourvoyeur": "bloques_pourvoyeur",
}


def libelle_anonyme(user):
    """Désignation d'un utilisateur sans révéler l'identité d'un consultant."""
    pourvoyeur = getattr(user, "pourvoyeur_profile", None)
    if pourvoyeur is not None:
        return pourvoyeur.nom_entreprise
    profil = getattr(user, "profil_roster", None)
    if profil is not None:
        return " · ".join(p for p in (profil.id_consultant, profil.titre_professionnel) if p) or "Consultant du roster"
    return "Utilisateur"


class ReseauConsultantsView(PortalAccessMixin, LoginRequiredMixin, ListView):
    """Annuaire des autres consultants du roster. Même filtrage d'accès que la liste des experts du pourvoyeur."""

    access_level = "consultant"
    template_name = "membres/reseau/liste.html"
    context_object_name = "profils"
    paginate_by = 24

    def get_queryset(self):
        queryset = (
            ConsultantProfile.publies()
            .exclude(user=self.request.user)
            .exclude(user_id__in=contacts.utilisateurs_bloques_ids(self.request.user))
            .select_related("user")
            .order_by("-date_validation")
        )
        recherche = self.request.GET.get("q", "").strip()
        if recherche:
            queryset = queryset.filter(
                Q(titre_professionnel__icontains=recherche)
                | Q(domaines_expertise__icontains=recherche)
                | Q(domaines_autres__icontains=recherche)
                | Q(publication_publique=True, user__first_name__icontains=recherche)
                | Q(publication_publique=True, user__last_name__icontains=recherche)
            ).distinct()
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        moi = self.request.user
        profils = list(context["object_list"])
        ids = [p.user_id for p in profils]
        relations = DemandeContact.objects.filter(
            Q(demandeur=moi, destinataire_id__in=ids) | Q(destinataire=moi, demandeur_id__in=ids),
            statut__in=["EN_ATTENTE", "ACCEPTEE"],
        )
        etat = {}
        for demande in relations:
            autre = demande.destinataire_id if demande.demandeur_id == moi.pk else demande.demandeur_id
            if demande.statut == "ACCEPTEE":
                etat[autre] = "ACCEPTEE"
            else:
                etat[autre] = "ENVOYEE" if demande.demandeur_id == moi.pk else "RECUE"
        for profil in profils:
            profil.relation = etat.get(profil.user_id)
            profil.identite_visible = profil.publication_publique or profil.relation == "ACCEPTEE"
        context["profils"] = profils
        context["recherche"] = self.request.GET.get("q", "").strip()
        return context


@login_required
@portal_access_required("consultant")
@require_POST
def reseau_demander(request, profil_id):
    profil = get_object_or_404(ConsultantProfile.publies(), pk=profil_id)
    try:
        contacts.creer_demande(request.user, profil.user, message=request.POST.get("message", ""))
    except DemandeImpossible as erreur:
        messages.error(request, str(erreur))
        return redirect("reseau_consultants")

    moi = getattr(request.user, "profil_roster", None)
    designation = libelle_anonyme(request.user) if moi else "Un consultant"
    lien = reverse("mises_en_contact")
    Notification.objects.create(
        user=profil.user, type="NEW_SOLLICITATION",
        message=f"{designation} souhaite entrer en relation avec vous.", url=lien,
    )
    envoyer(
        TypeCourrier.MISE_EN_RELATION_DEMANDEE,
        profil.user.email,
        "Une demande de mise en relation vous attend - AMEE",
        (
            f"{salutation(profil.user.first_name)}\n\nUn consultant du roster souhaite entrer en relation avec vous via la plateforme de l'AMEE.\n"
            f"Vous décidez de l'accepter ou de la refuser; aucune coordonnée n'est partagée.\n\n"
            f"Répondre : {absolute_url(lien)}\n\nL'équipe AMEE"
        ),
        utilisateur=profil.user,
    )
    messages.success(request, "Votre demande a été envoyée. Le consultant décidera de l'accepter ou non.")
    return redirect("reseau_consultants")


def _retour(request, defaut):
    return redirect(RETOURS_AUTORISES.get(request.POST.get("retour", ""), defaut))


@login_required
@require_POST
def bloquer_utilisateur(request, user_id):
    cible = get_object_or_404(User, pk=user_id)
    defaut = "bloques_pourvoyeur" if request.user.role == "POURVOYEUR" else "bloques_membre"
    try:
        contacts.bloquer(request.user, cible)
    except DemandeImpossible as erreur:
        messages.error(request, str(erreur))
    else:
        messages.success(request, "Utilisateur bloqué. Vous ne vous verrez plus et aucune demande n'est possible entre vous.")
    return _retour(request, defaut)


@login_required
@require_POST
def debloquer_utilisateur(request, user_id):
    cible = get_object_or_404(User, pk=user_id)
    if contacts.debloquer(request.user, cible):
        messages.success(request, "Utilisateur débloqué.")
    defaut = "bloques_pourvoyeur" if request.user.role == "POURVOYEUR" else "bloques_membre"
    return redirect(defaut)


def _liste_bloques(request, template):
    blocages = Blocage.objects.filter(bloqueur=request.user).select_related(
        "bloque__pourvoyeur_profile", "bloque__profil_roster"
    )
    lignes = [{"user": b.bloque, "libelle": libelle_anonyme(b.bloque), "date": b.cree_le} for b in blocages]
    return render(request, template, {"bloques": lignes})


@login_required
@portal_access_required("consultant")
def bloques_membre(request):
    return _liste_bloques(request, "membres/reseau/bloques.html")


@login_required
@portal_access_required("pourvoyeur")
def bloques_pourvoyeur(request):
    return _liste_bloques(request, "pourvoyeurs/bloques.html")
