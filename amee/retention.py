"""Suppression des données échues, selon les durées de conservation des paramètres du site.

Principe: une donnée n'est jamais supprimée tant qu'elle produit un effet (relation active, ticket
non résolu, enquête ouverte, sanction en cours, bannissement). Les durées se règlent dans le
back-office; la politique de confidentialité les affiche.
"""
import logging
from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

CLES = ("messages", "tickets", "incidents_sans_suite", "incidents_sanction", "notifications", "contacts", "courrier_envoye", "courrier_echec", "corbeille")
LIBELLES = {
    "messages": "conversation(s) échue(s)",
    "tickets": "ticket(s) résolu(s) échu(s)",
    "incidents_sans_suite": "signalement(s) classé(s) sans suite échu(s)",
    "incidents_sanction": "signalement(s) avec sanction échu(s)",
    "notifications": "notification(s) lue(s) échue(s)",
    "contacts": "message(s) de contact échu(s)",
    "courrier_envoye": "ligne(s) du journal d'e-mails envoyés échue(s)",
    "courrier_echec": "ligne(s) du journal d'e-mails en échec échue(s)",
    "corbeille": "élément(s) de la corbeille supprimé(s) définitivement",
}
CORBEILLE_JOURS = 30  # durée de séjour dans la corbeille du CMS avant suppression définitive
FENETRE_NIVEAU_1_MOIS = 12  # fin de la fenêtre de comptage d'un avertissement


def _reculer(maintenant, mois):
    from quality_control.sanctions import ajouter_mois

    return ajouter_mois(maintenant, -mois)


def _aware(valeur):
    """Date ou datetime -> datetime conscient du fuseau (minuit pour une date)."""
    if isinstance(valeur, datetime):
        return valeur
    return timezone.make_aware(datetime.combine(valeur, time.min))


def conversations_echues(maintenant, mois):
    from django.db.models.functions import Coalesce

    from messagerie.models import Conversation
    from messagerie.services import relation_active

    seuil = _reculer(maintenant, mois)
    candidates = (
        Conversation.objects.annotate(derniere=Coalesce("dernier_message_le", "cree_le"))
        .filter(derniere__lt=seuil).select_related("participant_a", "participant_b")
    )
    return [c for c in candidates if not relation_active(c.participant_a, c.participant_b)]


def tickets_echus(maintenant, mois):
    from tickets.models import Ticket

    return list(Ticket.objects.filter(statut="RESOLU", mis_a_jour_le__lt=_reculer(maintenant, mois)))


def _date_cloture(incident):
    if incident.date_cloture:
        return incident.date_cloture
    for ligne in sorted(incident.journal.all(), key=lambda l: l.cree_le, reverse=True):
        if ligne.action in ("CLOTURE_SANS_SUITE", "SANCTION"):
            return ligne.cree_le
    return incident.cree_le


def incidents_sans_suite_echus(maintenant, mois):
    from quality_control.models import IncidentReview

    seuil = _reculer(maintenant, mois)
    incidents = IncidentReview.objects.filter(statut="CLOTURE", sanction__isnull=True).prefetch_related("journal")
    return [i for i in incidents if _date_cloture(i) < seuil]


def fin_des_effets(sanction):
    """Date à laquelle la sanction ne produit plus d'effet, ou None si elle en produit encore (ou sans fin)."""
    from quality_control.sanctions import ajouter_mois

    if sanction.niveau == 1:
        if sanction.cible.statut_qualite == "SURVEILLANCE":
            return None
        return ajouter_mois(sanction.cree_le, FENETRE_NIVEAU_1_MOIS)
    if sanction.niveau == 2:
        return sanction.levee_le
    if sanction.decision_conseil == "REINTEGRATION" and sanction.date_conseil:
        return _aware(sanction.date_conseil)
    return None  # examen du Conseil en attente, ou bannissement: jamais supprimé automatiquement


def incidents_avec_sanction_echus(maintenant, mois):
    from quality_control.models import IncidentReview

    seuil = _reculer(maintenant, mois)
    incidents = IncidentReview.objects.filter(sanction__isnull=False).select_related("sanction", "sanction__cible")
    echus = []
    for incident in incidents:
        fin = fin_des_effets(incident.sanction)
        if fin is not None and fin < seuil:
            echus.append(incident)
    return echus


def notifications_echues(maintenant, mois):
    from portals.models import Notification

    return Notification.objects.filter(is_read=True, created_at__lt=_reculer(maintenant, mois))


def contacts_echus(maintenant, mois):
    """Messages du formulaire de contact échus. Un message encore « Nouveau » (jamais ouvert) n'est jamais supprimé."""
    from web_public.models import MessageContact

    return MessageContact.objects.exclude(statut="NOUVEAU").filter(cree_le__lt=_reculer(maintenant, mois))


def courrier_echu(maintenant, jours, statut):
    """Journal d'e-mails échu. Un e-mail encore EN_ATTENTE n'est jamais supprimé."""
    from datetime import timedelta

    from courrier.models import EmailEnFile

    return EmailEnFile.objects.filter(statut=statut, cree_le__lt=maintenant - timedelta(days=jours))


def corbeille_echue(maintenant, jours=CORBEILLE_JOURS):
    """Contenus du CMS dans la corbeille depuis plus de `jours` jours (articles, opportunités, ressources, galeries, photos, vidéos)."""
    from cms.models import Article, Gallery, Opportunity, Photo, Resource, Video

    seuil = maintenant - timedelta(days=jours)
    echus = []
    for modele in (Article, Opportunity, Resource, Photo, Video, Gallery):
        echus.extend(modele.tous.supprimes().filter(supprime_le__lt=seuil))
    return echus


def supprimer_definitivement(objet):
    """Supprime la ligne, ses dépendances et tous les fichiers qu'elles portent (Django ne retire jamais seul les fichiers)."""
    from django.db import models
    from django.db.models.deletion import Collector

    collecteur = Collector(using="default")
    collecteur.collect([objet])
    fichiers = []
    for instances in collecteur.data.values():
        for instance in instances:
            for champ in instance._meta.concrete_fields:
                if isinstance(champ, models.FileField):
                    valeur = getattr(instance, champ.attname)
                    if valeur:
                        fichiers.append((valeur.storage, valeur.name))
    objet.delete(definitif=True)
    for stockage, nom in fichiers:
        stockage.delete(nom)


def purger(maintenant=None, dry_run=False):
    """Supprime (ou compte, en simulation) les données échues. Renvoie le nombre d'éléments par catégorie."""
    from web_public.models import ParametresAssociation

    maintenant = maintenant or timezone.now()
    params = ParametresAssociation.charger()
    lots = {
        "messages": conversations_echues(maintenant, params.conservation_messages_mois),
        "tickets": tickets_echus(maintenant, params.conservation_tickets_mois),
        "incidents_sans_suite": incidents_sans_suite_echus(maintenant, params.conservation_incidents_sans_suite_mois),
        "incidents_sanction": incidents_avec_sanction_echus(maintenant, params.conservation_incidents_sanction_mois),
        "notifications": notifications_echues(maintenant, params.conservation_notifications_mois),
        "contacts": contacts_echus(maintenant, params.conservation_contacts_mois),
        "courrier_envoye": courrier_echu(maintenant, params.conservation_courrier_jours, "ENVOYE"),
        "courrier_echec": courrier_echu(maintenant, params.conservation_courrier_echec_jours, "ECHEC"),
        "corbeille": corbeille_echue(maintenant),
    }
    comptes = {cle: (lot.count() if hasattr(lot, "count") and not isinstance(lot, list) else len(lot)) for cle, lot in lots.items()}
    if dry_run:
        return comptes

    with transaction.atomic():
        for conversation in lots["messages"]:
            conversation.delete()  # les pièces jointes sont retirées du disque par le signal de messagerie
        for ticket in lots["tickets"]:
            ticket.delete()
        for incident in lots["incidents_sans_suite"] + lots["incidents_sanction"]:
            signalement = incident.signalement
            incident.delete()  # emporte la sanction et le journal
            if signalement is not None:
                signalement.delete()
        lots["notifications"].delete()
        lots["contacts"].delete()
        lots["courrier_envoye"].delete()
        lots["courrier_echec"].delete()
        for objet in lots["corbeille"]:
            if type(objet)._base_manager.filter(pk=objet.pk).exists():  # déjà emporté avec sa galerie
                supprimer_definitivement(objet)

    logger.info("Purge des données échues: %s", comptes)
    return comptes
