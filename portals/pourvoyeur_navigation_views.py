"""Listes de suivi du parcours pourvoyeur."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from interactions.models import ContactRequest, DemandeContact
from portals.decorators import portal_access_required


@login_required
@portal_access_required("pourvoyeur")
def invitations(request):
    contacts = (ContactRequest.objects.filter(mission__pourvoyeur=request.user)
                .select_related("mission", "consultant")
                .order_by("-cree_le"))
    statut = request.GET.get("statut", "")
    if statut in {"ENVOYE", "MISSION_CONFIRME", "REFUSE", "SANS_SUITE"}:
        contacts = contacts.filter(statut=statut)
    maintenant = timezone.now()
    for contact in contacts:
        contact.relance_disponible = (not contact.date_derniere_relance or
                                      maintenant - contact.date_derniere_relance >= timedelta(hours=48))
    return render(request, "pourvoyeurs/suivi/invitations.html", {"invitations": contacts, "statut": statut})


@login_required
@portal_access_required("pourvoyeur")
def missions_confirmees(request):
    contacts = (ContactRequest.objects.filter(
        mission__pourvoyeur=request.user, statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"])
        .select_related("mission", "consultant", "feedback")
        .order_by("-cree_le"))
    statut = request.GET.get("statut", "")
    if statut in {"MISSION_CONFIRME", "MISSION_TERMINEE"}:
        contacts = contacts.filter(statut=statut)
    return render(request, "pourvoyeurs/suivi/missions.html", {"missions_confirmees": contacts, "statut": statut})


@login_required
@portal_access_required("pourvoyeur")
def mises_en_relation_pourvoyeur(request):
    demandes = (DemandeContact.objects.filter(demandeur=request.user)
                .select_related("destinataire", "destinataire__profil_roster", "mission")
                .order_by("-cree_le"))
    statut = request.GET.get("statut", "")
    if statut in {"EN_ATTENTE", "ACCEPTEE", "REFUSEE", "RETIREE"}:
        demandes = demandes.filter(statut=statut)
    return render(request, "pourvoyeurs/experts/mises_en_relation.html", {"demandes": demandes, "statut": statut})


@login_required
@portal_access_required("pourvoyeur")
def ancien_suivi(request):
    """Les anciens liens de suivi restent utilisables."""
    from django.urls import reverse
    from django.http import HttpResponseRedirect
    from urllib.parse import urlencode

    mission_id = request.GET.get("mission", "")
    if request.GET.get("candidature_statut"):
        if mission_id.isdecimal() and request.user.missions.filter(pk=mission_id).exists():
            return redirect("pourvoyeur_mission_detail", pk=mission_id)
        return redirect("pourvoyeur_missions")

    demande_statut = request.GET.get("demande_statut", "")
    if demande_statut in {"EN_ATTENTE", "ACCEPTEE", "REFUSEE", "RETIREE"}:
        return HttpResponseRedirect(reverse("pourvoyeur_mises_en_relation") + "?" + urlencode({"statut": demande_statut}))

    statut = request.GET.get("statut", "")
    if statut in {"MISSION_CONFIRME", "MISSION_TERMINEE"}:
        return HttpResponseRedirect(reverse("pourvoyeur_missions_confirmees") + "?" + urlencode({"statut": statut}))
    if statut in {"ENVOYE", "REFUSE", "SANS_SUITE"}:
        return HttpResponseRedirect(reverse("pourvoyeur_invitations") + "?" + urlencode({"statut": statut}))
    return redirect("pourvoyeur_invitations")
