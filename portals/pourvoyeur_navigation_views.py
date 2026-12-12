"""Listes de suivi du parcours pourvoyeur."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone

from interactions.models import ContactRequest, DemandeContact
from portals.decorators import portal_access_required


STATUTS_INVITATION = {"ENVOYE": "En attente du consultant", "MISSION_CONFIRME": "Acceptée", "REFUSE": "Déclinée",
                      "MISSION_TERMINEE": "Mission terminée", "SANS_SUITE": "Appel clôturé"}
STATUTS_MISSION = {"MISSION_CONFIRME": "En cours", "MISSION_TERMINEE": "Terminée"}
STATUTS_RELATION = {"EN_ATTENTE": "En attente du consultant", "ACCEPTEE": "Acceptée", "REFUSEE": "Déclinée", "RETIREE": "Accès retiré"}


def _choix_appels_et_consultants(contacts_de_base):
    """Listes de choix (appels, consultants) tirées des invitations ou missions du pourvoyeur."""
    appels = {c.mission_id: c.mission.titre for c in contacts_de_base.select_related("mission")}
    consultants = {c.consultant_id: c.consultant.get_full_name() for c in contacts_de_base.select_related("consultant")}
    return (sorted(appels.items(), key=lambda x: x[1]), sorted(consultants.items(), key=lambda x: x[1]))


def _filtrer_contacts(request, base, statuts):
    from portals.listes import choix, puces

    contacts = base
    statut = choix(request, "statut", statuts)
    if statut:
        contacts = contacts.filter(statut=statut)
    mission = request.GET.get("mission", "")
    if mission.isdecimal():
        contacts = contacts.filter(mission_id=mission)
    consultant = request.GET.get("consultant", "")
    if consultant.isdecimal():
        contacts = contacts.filter(consultant_id=consultant)
    appels, consultants = _choix_appels_et_consultants(base)
    noms_appels, noms_consultants = {str(k): v for k, v in appels}, {str(k): v for k, v in consultants}
    liste_puces = puces(request, [
        ("statut", "Statut", lambda v: statuts.get(v)),
        ("mission", "Appel à mission", lambda v: noms_appels.get(v)),
        ("consultant", "Consultant", lambda v: noms_consultants.get(v)),
    ])
    return contacts, {"statuts": statuts, "appels": appels, "consultants": consultants, "puces": liste_puces,
                      "reinitialiser": request.path, "statut": statut}


@login_required
@portal_access_required("pourvoyeur")
def invitations(request):
    base = ContactRequest.objects.filter(mission__pourvoyeur=request.user)
    contacts, contexte = _filtrer_contacts(request, base, STATUTS_INVITATION)
    from portals.listes import pagine
    page = pagine(request, contacts.select_related("mission", "consultant").order_by("-cree_le"))
    contacts = list(page)
    maintenant = timezone.now()
    for contact in contacts:
        contact.relance_disponible = (not contact.date_derniere_relance or
                                      maintenant - contact.date_derniere_relance >= timedelta(hours=48))
        if contact.date_derniere_relance:
            contact.relance_possible_le = contact.date_derniere_relance + timedelta(hours=48)
    contexte["invitations"] = contacts
    contexte["page_obj"] = page
    contexte["total"] = base.count()
    return render(request, "pourvoyeurs/suivi/invitations.html", contexte)


@login_required
@portal_access_required("pourvoyeur")
def missions_confirmees(request):
    base = ContactRequest.objects.filter(
        mission__pourvoyeur=request.user, statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"])
    contacts, contexte = _filtrer_contacts(request, base, STATUTS_MISSION)
    from portals.listes import pagine
    page = pagine(request, contacts.select_related("mission", "consultant", "feedback").order_by("-cree_le"))
    contexte["missions_confirmees"] = list(page)
    contexte["page_obj"] = page
    contexte["total"] = base.count()
    contexte["retours_a_donner"] = ContactRequest.objects.filter(
        mission__pourvoyeur=request.user, statut="MISSION_TERMINEE", feedback__isnull=True).count()
    return render(request, "pourvoyeurs/suivi/missions.html", contexte)


@login_required
@portal_access_required("pourvoyeur")
def mises_en_relation_pourvoyeur(request):
    from portals.listes import choix, puces

    base = DemandeContact.objects.filter(demandeur=request.user)
    demandes = base
    statut = choix(request, "statut", STATUTS_RELATION)
    if statut:
        demandes = demandes.filter(statut=statut)
    from portals.listes import pagine
    page = pagine(request, demandes.select_related("destinataire", "destinataire__profil_roster", "mission").order_by("-cree_le"))
    return render(request, "pourvoyeurs/experts/mises_en_relation.html", {
        "demandes": list(page), "page_obj": page, "statut": statut, "statuts": STATUTS_RELATION, "total": base.count(),
        "puces": puces(request, [("statut", "Statut", lambda v: STATUTS_RELATION.get(v))]),
        "reinitialiser": request.path,
    })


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
