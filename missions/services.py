"""Partage nommé des appels à mission privés avec des consultants du réseau du pourvoyeur."""
from django.db import transaction
from django.urls import reverse

from accounts.models import User
from interactions.models import DemandeContact
from missions.models import MissionPartage
from portals.models import Notification


class PartageImpossible(Exception):
    """Partage refusé avec un message affichable."""


def consultants_partageables(pourvoyeur):
    """Consultants avec qui le pourvoyeur est déjà en relation: accès accordé (demande acceptée,
    y compris après une mission confirmée). Un consultant qui retire son accès ou qui bloque
    le pourvoyeur n'est plus proposé."""
    ids = DemandeContact.objects.filter(
        demandeur=pourvoyeur, statut="ACCEPTEE"
    ).values("destinataire_id")
    return (
        User.objects.filter(pk__in=ids, role="CONSULTANT", is_active=True, is_active_account=True)
        .order_by("last_name", "first_name")
    )


@transaction.atomic
def partager(mission, consultants):
    """Partage un appel à mission privé avec ces consultants; renvoie ceux qui viennent d'être ajoutés."""
    if mission.type_publication != "PRIVEE":
        raise PartageImpossible("Seul un appel à mission privé se partage nommément.")
    autorises = set(consultants_partageables(mission.pourvoyeur).values_list("pk", flat=True))
    ajoutes = []
    for consultant in consultants:
        if consultant.pk not in autorises:
            raise PartageImpossible(
                "Vous ne pouvez désigner que des consultants avec qui vous êtes déjà en relation."
            )
        _, cree = MissionPartage.objects.get_or_create(mission=mission, consultant=consultant)
        if cree:
            ajoutes.append(consultant)
            Notification.objects.create(
                user=consultant,
                type="MISSION_PRIVEE",
                message=f"Un appel à mission vous est réservé : {mission.titre}",
                url=reverse("consultant_mission_detail", args=[mission.pk]),
            )
    return ajoutes


def retirer_partage(mission, consultant):
    supprimes, _ = MissionPartage.objects.filter(mission=mission, consultant=consultant).delete()
    return supprimes > 0
