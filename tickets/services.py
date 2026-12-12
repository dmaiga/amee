"""Règles des tickets d'assistance: qui voit quoi, ouverture, réponses, statuts, notifications."""
import os

from django.db import transaction
from django.db.models import F, OuterRef, Q, Subquery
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
# L'assistance est ouverte aussi au candidat à l'adhésion (rôle VISITEUR), qui n'a pas encore d'espace membre.
ROLES_ASSISTANCE = ROLES_UTILISATEURS + ("VISITEUR",)
ROLES_BUREAU = ("SUPERADMIN", "BUREAU", "COMPTA")


class TicketImpossible(Exception):
    """Action refusée avec un message affichable."""


def est_bureau(user):
    return has_area_access(user, "bureau")


def peut_ouvrir_comme_utilisateur(user):
    """Toute personne d'un espace personnel peut demander de l'aide, y compris si elle a aussi un accès de gestion."""
    return (user.is_authenticated and user.is_active and user.is_active_account
            and user.role in ROLES_ASSISTANCE)


def membres_bureau():
    """Comptes du groupe de gestion (accès aux écrans de gestion)."""
    return (
        User.objects.filter(acces_gestion__actif=True, is_active=True, is_active_account=True)
        .distinct()
        .order_by("last_name", "first_name", "email")
    )


def _en_gestion(user, gestion):
    """`gestion` dit dans quel espace on agit; sans précision, on l'infère de l'accès de la personne."""
    return est_bureau(user) if gestion is None else gestion


def peut_voir(user, ticket, gestion=None):
    """En gestion: tout ticket, pour qui a l'accès. Dans l'espace personnel: ses propres tickets non internes."""
    if not user.is_authenticated or not user.is_active or not user.is_active_account:
        return False
    if _en_gestion(user, gestion):
        return est_bureau(user)
    return not ticket.interne and ticket.utilisateur_id == user.pk


def tickets_visibles(user, gestion=None):
    if _en_gestion(user, gestion):
        return Ticket.objects.all() if est_bureau(user) else Ticket.objects.none()
    return Ticket.objects.filter(utilisateur=user, interne=False)


def _url(ticket, gestion=False):
    """Adresse du ticket dans l'espace de son lecteur: la gestion pour le Bureau, l'espace personnel sinon."""
    return reverse("bo_ticket_detail" if gestion else "ticket_detail", args=[ticket.pk])


def _notifier(destinataires, ticket, message, exclure=None, gestion=False):
    for destinataire in destinataires:
        if exclure is not None and destinataire.pk == exclure.pk:
            continue
        Notification.objects.create(user=destinataire, type="TICKET", message=message, url=_url(ticket, gestion))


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
def _creer_message(ticket, auteur, texte, fichier=None):
    message = TicketMessage(ticket=ticket, auteur=auteur, texte=texte.strip())
    if fichier:
        message.nom_fichier = os.path.basename(fichier.name)[:120]
        message.fichier = fichier
    message.save()
    return message


@transaction.atomic
def ouvrir_par_utilisateur(utilisateur, sujet, categorie, texte, fichier=None):
    if not peut_ouvrir_comme_utilisateur(utilisateur):
        raise TicketImpossible("Ce compte ne peut pas ouvrir de ticket d'assistance.")
    ticket = Ticket.objects.create(
        sujet=sujet.strip(), categorie=categorie, utilisateur=utilisateur, ouvert_par=utilisateur
    )
    _creer_message(ticket, utilisateur, texte, fichier)
    _notifier(membres_bureau(), ticket, f"Nouveau ticket : {ticket.sujet}", exclure=utilisateur, gestion=True)
    return ticket


@transaction.atomic
def ouvrir_par_bureau(auteur, sujet, categorie, texte, utilisateur=None, interne=False, assigne_a=None, fichier=None):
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
    _creer_message(ticket, auteur, texte, fichier)
    if interne:
        _notifier(_destinataires_bureau(ticket, auteur), ticket, f"Ticket interne : {ticket.sujet}", gestion=True)
    else:
        _prevenir_utilisateur(ticket, "Le Bureau de l'AMEE vous a ouvert un ticket d'assistance.")
    return ticket


@transaction.atomic
def repondre(ticket, auteur, texte, gestion=None, fichier=None):
    gestion = _en_gestion(auteur, gestion)
    if not peut_voir(auteur, ticket, gestion):
        raise TicketImpossible("Vous n'avez pas accès à ce ticket.")
    message = _creer_message(ticket, auteur, texte, fichier)
    du_bureau = gestion

    if du_bureau and ticket.statut == "OUVERT":
        transition_status(ticket, "EN_COURS", actor=auteur, reason="Première réponse du Bureau")
    elif not du_bureau and ticket.statut == "RESOLU":
        transition_status(ticket, "OUVERT", actor=auteur, reason="Nouvelle réponse de l'utilisateur")
    ticket.save(update_fields=["mis_a_jour_le"])

    if du_bureau and not ticket.interne:
        _prevenir_utilisateur(ticket, "Le Bureau a répondu à votre ticket d'assistance.")
    elif du_bureau:
        _notifier(_destinataires_bureau(ticket, auteur), ticket, f"Réponse sur le ticket interne : {ticket.sujet}", gestion=True)
    else:
        _notifier(_destinataires_bureau(ticket, auteur), ticket, f"Réponse de l'utilisateur : {ticket.sujet}", gestion=True)
    return message


@transaction.atomic
def changer_statut(ticket, acteur, nouveau, gestion=None):
    gestion = _en_gestion(acteur, gestion)
    if not peut_voir(acteur, ticket, gestion):
        raise TicketImpossible("Vous n'avez pas accès à ce ticket.")
    if not gestion and nouveau != "RESOLU":
        raise TicketImpossible("Vous pouvez seulement indiquer que votre demande est résolue.")
    try:
        transition_status(ticket, nouveau, actor=acteur, reason="Changement de statut du ticket")
    except InvalidStatusTransition as erreur:
        raise TicketImpossible("Ce changement de statut n'est pas possible.") from erreur
    ticket.save(update_fields=["mis_a_jour_le"])
    if gestion and not ticket.interne:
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
        _notifier([cible], ticket, f"Un ticket vous est assigné : {ticket.sujet}", exclure=acteur, gestion=True)


# ---------- Pastilles : ce qui attend une réponse ----------

def _avec_dernier_message(tickets):
    """Ajoute l'auteur et la date du dernier message de chaque ticket."""
    dernier = TicketMessage.objects.filter(ticket=OuterRef("pk")).order_by("-cree_le", "-pk")
    return tickets.annotate(
        dernier_auteur_id=Subquery(dernier.values("auteur_id")[:1]),
        dernier_message_le=Subquery(dernier.values("cree_le")[:1]),
    )


def _non_lus(tickets):
    """Tickets d'un utilisateur dont le dernier message vient d'un autre (le Bureau) et qu'il n'a pas rouverts depuis."""
    return _avec_dernier_message(tickets).filter(
        Q(dernier_auteur_id__isnull=True) | ~Q(dernier_auteur_id=F("utilisateur_id"))
    ).filter(
        Q(lu_par_utilisateur_le__isnull=True) | Q(dernier_message_le__gt=F("lu_par_utilisateur_le"))
    )


def non_lus_utilisateur(user):
    """Nombre de tickets de l'utilisateur avec une réponse du Bureau qu'il n'a pas encore vue."""
    return _non_lus(Ticket.objects.filter(utilisateur=user, interne=False)).count()


def ids_non_lus(tickets):
    """Identifiants, parmi ces tickets, de ceux qui portent une réponse du Bureau non vue."""
    ids = set(_non_lus(tickets.model.objects.filter(pk__in=tickets.values("pk"))).values_list("pk", flat=True))
    return ids


def marquer_lu(ticket, user):
    """L'utilisateur concerné ouvre son ticket : ses réponses non vues sont désormais vues."""
    if ticket.utilisateur_id != user.pk or ticket.interne:
        return
    Ticket.objects.filter(pk=ticket.pk).update(lu_par_utilisateur_le=timezone.now())


def a_traiter_par_la_gestion():
    """Tickets qui attendent le Bureau : nouveaux (ouverts), ou dont le dernier message vient de l'utilisateur."""
    en_attente = _avec_dernier_message(Ticket.objects.exclude(statut="RESOLU")).filter(
        Q(statut="OUVERT") | Q(interne=False, dernier_auteur_id=F("utilisateur_id"))
    )
    return en_attente


# ---------- À qui le tour ----------

def _filtre_a_repondre(user):
    """Tickets non résolus dont la balle est dans le camp du Bureau : dernier message de l'utilisateur, ou d'un collègue (interne)."""
    return (Q(interne=False, dernier_auteur_id=F("utilisateur_id")) | Q(interne=True) & ~Q(dernier_auteur_id=user.pk))


def avec_tour(tickets, user, gestion):
    """Annote chaque ticket de `tour` : `clos`, `vous` (c'est à vous de répondre) ou `autre` (vous attendez l'autre partie)."""
    liste = list(_avec_dernier_message(tickets.model.objects.filter(pk__in=tickets.values("pk"))).values("pk", "statut", "interne", "utilisateur_id", "dernier_auteur_id"))
    return {t["pk"]: _tour(t, user, gestion) for t in liste}


def _tour(t, user, gestion):
    if t["statut"] == "RESOLU":
        return "clos"
    dernier = t["dernier_auteur_id"]
    if gestion:
        if t["interne"]:
            return "autre" if dernier == user.pk else "vous"
        return "vous" if dernier in (None, t["utilisateur_id"]) else "autre"
    return "autre" if dernier == user.pk else "vous"


def tour_du_ticket(ticket, user, gestion):
    dernier = ticket.messages.order_by("-cree_le", "-pk").values_list("auteur_id", flat=True).first()
    return _tour({"statut": ticket.statut, "interne": ticket.interne, "utilisateur_id": ticket.utilisateur_id,
                  "dernier_auteur_id": dernier}, user, gestion)
