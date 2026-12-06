"""Mise en contact entre pourvoyeurs d'emploi et consultants.

Règle unique: un pourvoyeur n'accède aux informations de contact d'un consultant (nom,
photo, email, téléphone, LinkedIn, CV public) que si le consultant a accepté sa demande.
"""
from datetime import timedelta

from django.db.models import BooleanField, ExpressionWrapper, Exists, OuterRef, Q
from django.utils import timezone
from django.db import transaction

from interactions.models import DemandeContact

DELAI_NOUVELLE_DEMANDE_JOURS = 30
MAX_DEMANDES_EN_ATTENTE = 20


class DemandeImpossible(Exception):
    """Demande refusée avec un message affichable."""


def acces_contact_annotation(pourvoyeur, consultant_ref="user"):
    """Expression à annoter sur des profils roster: le pourvoyeur a-t-il l'accès?"""
    accord = DemandeContact.objects.filter(
        pourvoyeur=pourvoyeur, consultant=OuterRef(consultant_ref), statut="ACCEPTEE"
    )
    return ExpressionWrapper(Q(Exists(accord)), output_field=BooleanField())


def pourvoyeur_a_acces(pourvoyeur, consultant):
    if (not pourvoyeur.is_authenticated or pourvoyeur.role != "CLIENT"
            or not pourvoyeur.is_active or not pourvoyeur.is_active_account):
        return False
    return DemandeContact.objects.filter(
        pourvoyeur=pourvoyeur, consultant=consultant, statut="ACCEPTEE"
    ).exists()


def derniere_demande(pourvoyeur, consultant):
    return DemandeContact.objects.filter(pourvoyeur=pourvoyeur, consultant=consultant).first()


@transaction.atomic
def accorder_acces(pourvoyeur, consultant, mission=None):
    """Accès accordé d'office (mission confirmée): sans effet s'il existe déjà."""
    demande, creee = DemandeContact.objects.get_or_create(
        pourvoyeur=pourvoyeur,
        consultant=consultant,
        statut__in=["EN_ATTENTE", "ACCEPTEE"],
        defaults={"statut": "ACCEPTEE", "mission": mission, "repondu_le": timezone.now()},
    )
    if not creee and demande.statut == "EN_ATTENTE":
        from workflow.transitions import transition_status
        transition_status(demande, "ACCEPTEE", reason="Accès accordé après confirmation de mission")
        demande.repondu_le = timezone.now()
        demande.save(update_fields=["repondu_le"])
    return demande


def creer_demande(pourvoyeur, consultant, message="", mission=None):
    """Crée une demande en attente, ou lève `DemandeImpossible` avec la raison."""
    if (pourvoyeur.role != "CLIENT" or not pourvoyeur.is_active
            or not pourvoyeur.is_active_account):
        raise DemandeImpossible("Seuls les pourvoyeurs d'emploi peuvent demander une mise en contact.")

    if mission is not None and mission.client_id != pourvoyeur.pk:
        raise DemandeImpossible("Cette mission ne vous appartient pas.")

    existante = DemandeContact.objects.filter(pourvoyeur=pourvoyeur, consultant=consultant)
    if existante.filter(statut="ACCEPTEE").exists():
        raise DemandeImpossible("Vous avez déjà accès aux informations de ce consultant.")
    if existante.filter(statut="EN_ATTENTE").exists():
        raise DemandeImpossible("Une demande est déjà en attente de réponse.")

    derniere_refus = existante.filter(statut__in=["REFUSEE", "RETIREE"]).order_by("-repondu_le").first()
    if derniere_refus and derniere_refus.repondu_le:
        reprise = derniere_refus.repondu_le + timedelta(days=DELAI_NOUVELLE_DEMANDE_JOURS)
        if timezone.now() < reprise:
            raise DemandeImpossible(
                f"Le consultant a décliné une précédente demande. Vous pourrez en refaire une à partir du {reprise:%d/%m/%Y}."
            )

    en_attente = DemandeContact.objects.filter(pourvoyeur=pourvoyeur, statut="EN_ATTENTE").count()
    if en_attente >= MAX_DEMANDES_EN_ATTENTE:
        raise DemandeImpossible(
            f"Vous avez déjà {MAX_DEMANDES_EN_ATTENTE} demandes en attente. Attendez des réponses avant d'en faire d'autres."
        )

    return DemandeContact.objects.create(
        pourvoyeur=pourvoyeur, consultant=consultant, mission=mission, message=message.strip()[:1000]
    )


@transaction.atomic
def repondre(demande, accepte):
    if demande.statut != "EN_ATTENTE":
        raise DemandeImpossible("Cette demande a déjà reçu une réponse.")
    from workflow.transitions import transition_status
    transition_status(demande, "ACCEPTEE" if accepte else "REFUSEE", reason="Réponse du consultant")
    demande.repondu_le = timezone.now()
    demande.save(update_fields=["repondu_le"])
    return demande


@transaction.atomic
def retirer_acces(demande):
    if demande.statut != "ACCEPTEE":
        raise DemandeImpossible("Aucun accès à retirer.")
    from workflow.transitions import transition_status
    transition_status(demande, "RETIREE", reason="Accès retiré par le consultant")
    demande.repondu_le = timezone.now()
    demande.save(update_fields=["repondu_le"])
    return demande
