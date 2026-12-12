"""Mise en relation entre pourvoyeurs d'emploi et consultants.

Règle unique: un pourvoyeur n'accède aux informations de contact d'un consultant (nom,
photo, email, téléphone, LinkedIn, CV public) que si le consultant a accepté sa demande.
"""
from datetime import timedelta

from django.db.models import BooleanField, ExpressionWrapper, Exists, OuterRef, Q
from django.utils import timezone
from django.db import transaction

from interactions.models import Blocage, DemandeContact
from quality_control.restrictions import MESSAGE_COMPTE_RESTREINT, compte_restreint

def delai_nouvelle_demande_jours():
    """Délai modifiable depuis le back-office (paramètres de l'association)."""
    from web_public.models import ParametresAssociation
    return ParametresAssociation.charger().delai_nouvelle_demande_jours


def reprise_possible_le(demandeur, destinataire):
    """Date à partir de laquelle une nouvelle demande est permise après un refus ou un retrait, sinon `None`."""
    dernier = (DemandeContact.objects.filter(demandeur=demandeur, destinataire=destinataire,
                                             statut__in=["REFUSEE", "RETIREE"], repondu_le__isnull=False)
               .order_by("-repondu_le").first())
    if dernier is None:
        return None
    reprise = dernier.repondu_le + timedelta(days=delai_nouvelle_demande_jours())
    return reprise if timezone.now() < reprise else None


def plafond_demandes_en_attente():
    """Plafond modifiable depuis le back-office (paramètres de l'association)."""
    from web_public.models import ParametresAssociation
    return ParametresAssociation.charger().max_demandes_contact_en_attente


class DemandeImpossible(Exception):
    """Demande refusée avec un message affichable."""


def acces_contact_annotation(pourvoyeur, consultant_ref="user"):
    """Expression à annoter sur des profils roster: le pourvoyeur a-t-il l'accès?"""
    accord = DemandeContact.objects.filter(
        demandeur=pourvoyeur, destinataire=OuterRef(consultant_ref), statut="ACCEPTEE"
    )
    return ExpressionWrapper(Q(Exists(accord)), output_field=BooleanField())


def pourvoyeur_a_acces(pourvoyeur, consultant):
    if (not pourvoyeur.is_authenticated or pourvoyeur.role != "POURVOYEUR"
            or not pourvoyeur.is_active or not pourvoyeur.is_active_account):
        return False
    return DemandeContact.objects.filter(
        demandeur=pourvoyeur, destinataire=consultant, statut="ACCEPTEE"
    ).exists()


def derniere_demande(demandeur, destinataire):
    return DemandeContact.objects.filter(demandeur=demandeur, destinataire=destinataire).first()


@transaction.atomic
def accorder_acces(pourvoyeur, consultant, mission=None):
    """Accès accordé d'office (mission confirmée): sans effet s'il existe déjà."""
    demande, creee = DemandeContact.objects.get_or_create(
        demandeur=pourvoyeur,
        destinataire=consultant,
        statut__in=["EN_ATTENTE", "ACCEPTEE"],
        defaults={"statut": "ACCEPTEE", "mission": mission, "repondu_le": timezone.now()},
    )
    if not creee and demande.statut == "EN_ATTENTE":
        from workflow.transitions import transition_status
        transition_status(demande, "ACCEPTEE", reason="Accès accordé après confirmation de mission")
        demande.repondu_le = timezone.now()
        demande.save(update_fields=["repondu_le"])
    return demande


def utilisateurs_bloques_ids(user):
    """Identifiants des utilisateurs bloqués par `user` ou qui l'ont bloqué (invisibles dans les deux sens)."""
    ids = set(Blocage.objects.filter(bloqueur=user).values_list("bloque_id", flat=True))
    ids |= set(Blocage.objects.filter(bloque=user).values_list("bloqueur_id", flat=True))
    return ids


def sont_bloques(a, b):
    return Blocage.objects.filter(Q(bloqueur=a, bloque=b) | Q(bloqueur=b, bloque=a)).exists()


def _verifier_demandeur(demandeur, destinataire, mission):
    if not demandeur.is_active or not demandeur.is_active_account:
        raise DemandeImpossible("Votre compte ne permet pas d'envoyer cette demande.")
    if demandeur.pk == destinataire.pk:
        raise DemandeImpossible("Vous ne pouvez pas vous adresser une demande à vous-même.")
    if compte_restreint(demandeur):
        raise DemandeImpossible(MESSAGE_COMPTE_RESTREINT)
    if destinataire.role != "CONSULTANT":
        raise DemandeImpossible("Cette personne ne peut pas recevoir de demande de mise en relation.")
    if destinataire.profil_prive:
        raise DemandeImpossible("Ce consultant n'est pas joignable pour une nouvelle mise en relation.")

    if demandeur.role == "POURVOYEUR":
        if mission is not None and mission.pourvoyeur_id != demandeur.pk:
            raise DemandeImpossible("Cet appel à mission ne vous appartient pas.")
    elif demandeur.role == "CONSULTANT":
        profil = getattr(demandeur, "profil_roster", None)
        if profil is None or not profil.est_actif_roster:
            raise DemandeImpossible("Seuls les consultants validés du roster peuvent demander une mise en relation à un autre consultant.")
        if mission is not None:
            raise DemandeImpossible("Une demande entre consultants n'est pas liée à un appel à mission.")
    else:
        raise DemandeImpossible("Seuls les pourvoyeurs d'emploi et les consultants peuvent demander une mise en relation.")

    if sont_bloques(demandeur, destinataire):
        raise DemandeImpossible("Cette personne n'est pas joignable.")


def creer_demande(demandeur, destinataire, message="", mission=None):
    """Crée une demande en attente (le demandeur est un pourvoyeur ou un consultant), ou lève `DemandeImpossible`."""
    _verifier_demandeur(demandeur, destinataire, mission)

    existante = DemandeContact.objects.filter(demandeur=demandeur, destinataire=destinataire)
    if existante.filter(statut="ACCEPTEE").exists():
        raise DemandeImpossible(
            "Vous avez déjà accès aux informations de ce consultant." if demandeur.role == "POURVOYEUR"
            else "Vous êtes déjà en relation avec ce consultant."
        )
    if existante.filter(statut="EN_ATTENTE").exists():
        raise DemandeImpossible("Une demande est déjà en attente de réponse.")

    if demandeur.role == "CONSULTANT":
        sens_inverse = DemandeContact.objects.filter(
            demandeur=destinataire, destinataire=demandeur, statut__in=["EN_ATTENTE", "ACCEPTEE"]
        )
        if sens_inverse.exists():
            raise DemandeImpossible(
                "Cette personne vous a déjà envoyé une demande, ou vous êtes déjà en relation. Répondez-y depuis « Mises en relation »."
            )

    reprise = reprise_possible_le(demandeur, destinataire)
    if reprise:
        raise DemandeImpossible(
            f"Une précédente demande n'a pas abouti. Vous pourrez en refaire une à partir du {timezone.localtime(reprise):%d/%m/%Y}."
        )

    en_attente = DemandeContact.objects.filter(demandeur=demandeur, statut="EN_ATTENTE").count()
    plafond = plafond_demandes_en_attente()
    if en_attente >= plafond:
        raise DemandeImpossible(
            f"Vous avez déjà {plafond} demandes en attente. Attendez des réponses avant d'en faire d'autres."
        )

    return DemandeContact.objects.create(
        demandeur=demandeur, destinataire=destinataire, mission=mission, message=message.strip()[:1000]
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


def _peut_bloquer(bloqueur, cible):
    return (bloqueur.pk != cible.pk and bloqueur.role in ("POURVOYEUR", "CONSULTANT")
            and cible.role in ("POURVOYEUR", "CONSULTANT") and bloqueur.is_active and bloqueur.is_active_account)


@transaction.atomic
def bloquer(bloqueur, cible):
    """Bloque `cible`: clôt les demandes en cours entre eux (en attente refusées, accès retirés)."""
    if not _peut_bloquer(bloqueur, cible):
        raise DemandeImpossible("Ce blocage n'est pas possible.")
    blocage, _ = Blocage.objects.get_or_create(bloqueur=bloqueur, bloque=cible)

    from workflow.transitions import transition_status
    en_cours = DemandeContact.objects.filter(
        Q(demandeur=bloqueur, destinataire=cible) | Q(demandeur=cible, destinataire=bloqueur),
        statut__in=["EN_ATTENTE", "ACCEPTEE"],
    )
    for demande in en_cours:
        transition_status(
            demande, "REFUSEE" if demande.statut == "EN_ATTENTE" else "RETIREE", actor=bloqueur,
            reason="Blocage entre les deux utilisateurs",
        )
        demande.repondu_le = timezone.now()
        demande.save(update_fields=["repondu_le"])
    return blocage


def debloquer(bloqueur, cible):
    supprimes, _ = Blocage.objects.filter(bloqueur=bloqueur, bloque=cible).delete()
    return supprimes > 0
