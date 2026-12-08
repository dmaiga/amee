"""Règles des tickets d'assistance: qui voit quoi, ouverture, réponses, statuts, notifications."""
from django.db import transaction
from django.db.models import Q
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from amee.access import has_area_access
from amee.mailing import absolute_url, salutation
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from portals.models import Notification
from tickets.models import Ticket, TicketMessage
from workflow.transitions import InvalidStatusTransition, transition_status

ROLES_UTILISATEURS = ("MEMBER", "CONSULTANT", "POURVOYEUR")
ROLES_BUREAU = ("SUPERADMIN", "BUREAU", "COMPTA")


class TicketImpossible(Exception):
    """Action refusée avec un message affichable."""


def est_bureau(user):
    return has_area_access(user, "bureau")


def peut_ouvrir_comme_utilisateur(user):
    return (user.is_authenticated and user.is_active and user.is_active_account
            and user.role in ROLES_UTILISATEURS and not est_bureau(user))


def membres_bureau():
    """Comptes qui ont accès aux écrans du Bureau: rôles du Bureau et membres du mandat en cours."""
    aujourd_hui = timezone.now().date()
    siege = Q(
        membership__boardmembership__mandat__actif=True,
        membership__statut="VALIDE",
        membership__date_expiration__gte=aujourd_hui,
    )
    return (
        User.objects.filter(Q(role__in=ROLES_BUREAU) | siege, is_active=True, is_active_account=True)
        .distinct()
        .order_by("last_name", "first_name", "email")
    )


def peut_voir(user, ticket):
    if not user.is_authenticated or not user.is_active or not user.is_active_account:
        return False
    if est_bureau(user):
        return True
    return not ticket.interne and ticket.utilisateur_id == user.pk


def tickets_visibles(user):
    if est_bureau(user):
        return Ticket.objects.all()
    return Ticket.objects.filter(utilisateur=user, interne=False)


def _url(ticket):
    return reverse("ticket_detail", args=[ticket.pk])


def _notifier(destinataires, ticket, message, exclure=None):
    for destinataire in destinataires:
        if exclure is not None and destinataire.pk == exclure.pk:
            continue
        Notification.objects.create(user=destinataire, type="TICKET", message=message, url=_url(ticket))


def _destinataires_bureau(ticket, auteur):
    if ticket.assigne_a_id and ticket.assigne_a_id != auteur.pk:
        return [ticket.assigne_a]
    if ticket.assigne_a_id:
        return []
    return [m for m in membres_bureau() if m.pk != auteur.pk]


def _prevenir_utilisateur(ticket, texte_mail):
    utilisateur = ticket.utilisateur
    _notifier([utilisateur], ticket, f"Le Bureau vous a écrit : {ticket.sujet}")
    envoyer(
        TypeCourrier.TICKET,
        utilisateur.email,
        f"Assistance : {ticket.sujet} - AMEE",
        f"{salutation(utilisateur.first_name)}\n\n{texte_mail}\n\nConsulter et répondre : {absolute_url(_url(ticket))}\n\nL'équipe AMEE",
        utilisateur=utilisateur,
    )


@transaction.atomic
def ouvrir_par_utilisateur(utilisateur, sujet, categorie, texte):
    if not peut_ouvrir_comme_utilisateur(utilisateur):
        raise TicketImpossible("Ce compte ne peut pas ouvrir de ticket d'assistance.")
    ticket = Ticket.objects.create(
        sujet=sujet.strip(), categorie=categorie, utilisateur=utilisateur, ouvert_par=utilisateur
    )
    TicketMessage.objects.create(ticket=ticket, auteur=utilisateur, texte=texte.strip())
    _notifier(membres_bureau(), ticket, f"Nouveau ticket : {ticket.sujet}")
    return ticket


@transaction.atomic
def ouvrir_par_bureau(auteur, sujet, categorie, texte, utilisateur=None, interne=False, assigne_a=None):
    if not est_bureau(auteur):
        raise TicketImpossible("Seul le Bureau peut ouvrir ce type de ticket.")
    if interne:
        utilisateur = None
    elif utilisateur is None:
        raise TicketImpossible("Choisissez l'utilisateur concerné, ou cochez « ticket interne ».")
    elif not peut_ouvrir_comme_utilisateur(utilisateur):
        raise TicketImpossible("Cet utilisateur ne peut pas recevoir de ticket.")
    if assigne_a is not None and not membres_bureau().filter(pk=assigne_a.pk).exists():
        raise TicketImpossible("La personne désignée ne fait pas partie du Bureau.")

    ticket = Ticket.objects.create(
        sujet=sujet.strip(), categorie=categorie, utilisateur=utilisateur, ouvert_par=auteur,
        interne=interne, assigne_a=assigne_a,
    )
    TicketMessage.objects.create(ticket=ticket, auteur=auteur, texte=texte.strip())
    if interne:
        _notifier(_destinataires_bureau(ticket, auteur), ticket, f"Ticket interne : {ticket.sujet}")
    else:
        _prevenir_utilisateur(ticket, "Le Bureau de l'AMEE vous a ouvert un ticket d'assistance.")
    return ticket


@transaction.atomic
def repondre(ticket, auteur, texte):
    if not peut_voir(auteur, ticket):
        raise TicketImpossible("Vous n'avez pas accès à ce ticket.")
    message = TicketMessage.objects.create(ticket=ticket, auteur=auteur, texte=texte.strip())
    du_bureau = est_bureau(auteur)

    if du_bureau and ticket.statut == "OUVERT":
        transition_status(ticket, "EN_COURS", actor=auteur, reason="Première réponse du Bureau")
    elif not du_bureau and ticket.statut == "RESOLU":
        transition_status(ticket, "OUVERT", actor=auteur, reason="Nouvelle réponse de l'utilisateur")
    ticket.save(update_fields=["mis_a_jour_le"])

    if du_bureau and not ticket.interne:
        _prevenir_utilisateur(ticket, "Le Bureau a répondu à votre ticket d'assistance.")
    elif du_bureau:
        _notifier(_destinataires_bureau(ticket, auteur), ticket, f"Réponse sur le ticket interne : {ticket.sujet}")
    else:
        _notifier(_destinataires_bureau(ticket, auteur), ticket, f"Réponse de l'utilisateur : {ticket.sujet}")
    return message


@transaction.atomic
def changer_statut(ticket, acteur, nouveau):
    if not peut_voir(acteur, ticket):
        raise TicketImpossible("Vous n'avez pas accès à ce ticket.")
    if not est_bureau(acteur) and nouveau != "RESOLU":
        raise TicketImpossible("Vous pouvez seulement indiquer que votre demande est résolue.")
    try:
        transition_status(ticket, nouveau, actor=acteur, reason="Changement de statut du ticket")
    except InvalidStatusTransition as erreur:
        raise TicketImpossible("Ce changement de statut n'est pas possible.") from erreur
    ticket.save(update_fields=["mis_a_jour_le"])
    if est_bureau(acteur) and not ticket.interne:
        _notifier([ticket.utilisateur], ticket, f"Votre ticket est maintenant : {ticket.get_statut_display().lower()}")


@transaction.atomic
def assigner(ticket, acteur, cible):
    if not est_bureau(acteur):
        raise TicketImpossible("Seul le Bureau peut assigner un ticket.")
    if cible is not None and not membres_bureau().filter(pk=cible.pk).exists():
        raise TicketImpossible("La personne désignée ne fait pas partie du Bureau.")
    ticket.assigne_a = cible
    ticket.save(update_fields=["assigne_a", "mis_a_jour_le"])
    if cible is not None:
        _notifier([cible], ticket, f"Un ticket vous est assigné : {ticket.sujet}", exclure=acteur)
