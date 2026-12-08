"""Déclaration d'un problème par le pourvoyeur ou le consultant d'une collaboration."""
from django.db import transaction
from django.urls import reverse

from portals.models import Notification
from quality_control.models import IncidentReview, Signalement

STATUTS_COLLABORATION = ("MISSION_CONFIRME", "MISSION_TERMINEE")

LIBELLES_AUTEUR = {
    "OUVERT": "Reçu, en attente d'examen",
    "ENQUETE": "En cours d'examen par le Bureau",
    "ANALYSE": "En cours d'examen par le Bureau",
    "CLOTURE": "Examiné et clos",
}


class SignalementImpossible(Exception):
    """Déclaration refusée avec un message affichable."""


def peut_signaler(user, contact):
    return (
        user.is_authenticated and user.is_active and user.is_active_account
        and contact.statut in STATUTS_COLLABORATION
        and user.pk in (contact.pourvoyeur_id, contact.consultant_id)
    )


def _autre_partie(user, contact):
    return contact.consultant if user.pk == contact.pourvoyeur_id else contact.pourvoyeur


@transaction.atomic
def creer_signalement(auteur, contact, categorie, description):
    if not peut_signaler(auteur, contact):
        raise SignalementImpossible("Vous ne pouvez signaler un problème que sur une collaboration en cours ou terminée qui vous concerne.")
    if categorie not in dict(Signalement.CATEGORIES):
        raise SignalementImpossible("Choisissez une catégorie.")
    description = (description or "").strip()
    if len(description) < 20:
        raise SignalementImpossible("Décrivez les faits en quelques phrases (20 caractères au minimum).")

    en_cours = Signalement.objects.filter(contact_request=contact, auteur=auteur).exclude(incident__statut="CLOTURE")
    if en_cours.exists():
        raise SignalementImpossible("Vous avez déjà un signalement en cours d'examen sur cette collaboration.")

    signalement = Signalement.objects.create(
        contact_request=contact, auteur=auteur, cible=_autre_partie(auteur, contact),
        categorie=categorie, description=description,
    )
    incident = IncidentReview.objects.create(
        contact_request=contact, cible=signalement.cible, signalement=signalement
    )
    incident.journaliser(auteur, "RECEPTION", signalement.get_categorie_display())

    from tickets.services import membres_bureau
    for membre in membres_bureau():
        Notification.objects.create(
            user=membre, type="SIGNALEMENT",
            message=f"Nouveau signalement sur la mission « {contact.mission.titre} »",
            url=reverse("bo_incident_detail", args=[incident.pk]),
        )
    return signalement


def statut_pour_auteur(signalement):
    incident = getattr(signalement, "incident", None)
    return LIBELLES_AUTEUR.get(incident.statut if incident else "OUVERT", "Reçu")
