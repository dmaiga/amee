"""Sanctions des consultants (cahier des charges, section « Contrôle qualité »).

Principe retenu: un incident ne sanctionne pas directement. Une enquête est menée et, si elle
est confirmée, une sanction est appliquée puis suivie dans le temps par le Bureau.

- Niveau 1: avertissement et mise sous surveillance (reste visible); médiation hors système.
- Niveau 2: suspension de 1 à 3 mois, avec date de fin et levée.
- Niveau 3: suspension jusqu'à l'examen par le Conseil, qui peut prononcer le bannissement.
Le niveau suit le nombre de sanctions des 12 derniers mois. La médiation, la formation et la
décision du Conseil se passent hors du système: on n'en garde que la trace (date, décision,
commentaire).
"""
import calendar
import logging
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from amee.mailing import absolute_url, send_mail_logged

logger = logging.getLogger(__name__)

FENETRE_JOURS = 365  # le compteur porte sur les 12 derniers mois


def ajouter_mois(date, mois):
    index = date.month - 1 + mois
    annee, mois_cible = date.year + index // 12, index % 12 + 1
    jour = min(date.day, calendar.monthrange(annee, mois_cible)[1])
    return date.replace(year=annee, month=mois_cible, day=jour)


def sanctions_recentes(consultant, a_la_date=None):
    from quality_control.models import Signalement

    reference = a_la_date or timezone.now()
    return Signalement.objects.filter(
        consultant=consultant, cree_le__gte=reference - timedelta(days=FENETRE_JOURS)
    )


def niveau_suivant(consultant, a_la_date=None):
    """1 pour une première sanction sur 12 mois, 2 pour la deuxième, 3 à partir de la troisième."""
    return min(sanctions_recentes(consultant, a_la_date).count() + 1, 3)


def sanction_active(consultant):
    """La sanction la plus récente qui produit encore un effet, ou None."""
    from quality_control.models import Signalement

    for signalement in Signalement.objects.filter(consultant=consultant).order_by("-cree_le"):
        if signalement.en_cours:
            return signalement
    return None


def _prevenir(signalement, message):
    from portals.models import Notification

    consultant = signalement.consultant
    lien = reverse("roster_dashboard")
    Notification.objects.create(user=consultant, type="SANCTION", message=message, url=lien)
    send_mail_logged(
        "Information sur votre profil - AMEE",
        f"Bonjour {consultant.first_name or ''},\n\n{message}\n\n"
        f"Vous pouvez consulter la situation de votre profil ici : {absolute_url(lien)}\n"
        f"Pour toute question, contactez le Bureau de l'AMEE.\n\nL'équipe AMEE",
        consultant.email,
    )


@transaction.atomic
def appliquer(signalement):
    """Effets d'un nouveau signalement sur le consultant."""
    consultant = signalement.consultant
    maintenant = timezone.now()

    if signalement.niveau == 1:
        nouveau_statut = "SURVEILLANCE"
        message = ("Un signalement a été confirmé après enquête: votre profil est placé sous surveillance. "
                   "Il reste visible. Le Bureau vous contactera pour en discuter (médiation).")
    elif signalement.niveau == 2:
        signalement.date_debut = maintenant
        signalement.date_fin = ajouter_mois(maintenant, signalement.duree_mois)
        signalement.save(update_fields=["date_debut", "date_fin"])
        nouveau_statut = "SUSPENDU"
        message = (f"Un second signalement a été confirmé: votre profil est suspendu pour {signalement.duree_mois} mois, "
                   f"jusqu'au {signalement.date_fin:%d/%m/%Y}. Il n'apparaît plus dans le roster pendant cette période.")
    else:
        signalement.date_debut = maintenant
        signalement.save(update_fields=["date_debut"])
        nouveau_statut = "SUSPENDU"
        message = ("Un troisième signalement sur 12 mois a été confirmé: votre profil est suspendu en attendant "
                   "l'examen de votre situation par le Conseil, qui peut décider d'un bannissement du roster.")

    from workflow.transitions import transition_status
    transition_status(consultant, nouveau_statut, reason=f"Sanction niveau {signalement.niveau}", field_name="statut_qualite")
    consultant.save()  # le signal de comptes met aussi le consultant indisponible
    _prevenir(signalement, message)


def _rendre_visible(consultant, statut, reason="Fin de sanction"):
    from workflow.transitions import transition_status
    transition_status(consultant, statut, reason=reason, field_name="statut_qualite")
    consultant.save()
    profil = getattr(consultant, "profil_roster", None)
    if profil and statut != "BANNI" and not profil.est_disponible:
        profil.est_disponible = True  # il pourra se remettre indisponible depuis son espace
        profil.save(update_fields=["est_disponible"])


@transaction.atomic
def lever_suspension(signalement, automatique=False):
    """Fin d'une suspension de niveau 2 (échéance atteinte ou décision du Bureau)."""
    if signalement.niveau != 2 or signalement.levee_le:
        raise ValidationError("Cette suspension n'est pas en cours.")
    signalement.levee_le = timezone.now()
    signalement.save(update_fields=["levee_le"])
    consultant = signalement.consultant
    if consultant.statut_qualite == "SUSPENDU":
        _rendre_visible(consultant, "NORMAL", reason="Suspension arrivée à échéance" if automatique else "Suspension levée")
        _prevenir(signalement, "Votre suspension est terminée: votre profil est de nouveau visible dans le roster.")
    return signalement


def lever_suspensions_echues(maintenant=None):
    """Lève toutes les suspensions dont la date de fin est passée. Renvoie le nombre de levées."""
    from quality_control.models import Signalement

    maintenant = maintenant or timezone.now()
    echues = Signalement.objects.filter(niveau=2, levee_le__isnull=True, date_fin__lte=maintenant)
    n = 0
    for signalement in echues.select_related("consultant"):
        lever_suspension(signalement, automatique=True)
        n += 1
    return n


@transaction.atomic
def enregistrer_mediation(signalement, date, commentaire):
    if signalement.niveau != 1:
        raise ValidationError("La médiation concerne les avertissements (niveau 1).")
    if not commentaire.strip():
        raise ValidationError("Un commentaire est obligatoire (ce qui a été convenu, formation proposée...).")
    signalement.mediation_le = date
    signalement.mediation_commentaire = commentaire.strip()
    signalement.save(update_fields=["mediation_le", "mediation_commentaire"])


@transaction.atomic
def enregistrer_decision_conseil(signalement, decision, date, commentaire):
    """Trace de la décision du Conseil (prise hors système) et son effet sur le consultant."""
    if signalement.niveau != 3 or signalement.decision_conseil:
        raise ValidationError("Aucun examen du Conseil en attente pour ce signalement.")
    if decision not in dict(signalement.DECISIONS_CONSEIL):
        raise ValidationError("Décision du Conseil inconnue.")
    if not commentaire.strip():
        raise ValidationError("Un commentaire est obligatoire.")

    signalement.decision_conseil = decision
    signalement.date_conseil = date
    signalement.commentaire_conseil = commentaire.strip()
    signalement.save(update_fields=["decision_conseil", "date_conseil", "commentaire_conseil"])

    consultant = signalement.consultant
    if decision == "BANNISSEMENT":
        from workflow.transitions import transition_status
        transition_status(consultant, "BANNI", reason="Décision de bannissement du Conseil", field_name="statut_qualite")
        consultant.save()
        _prevenir(signalement, "Après examen, le Conseil a décidé de votre bannissement du roster de l'AMEE.")
    else:
        _rendre_visible(consultant, "SURVEILLANCE", reason="Décision de réintégration du Conseil")
        _prevenir(signalement, "Après examen, le Conseil n'a pas prononcé de bannissement: votre profil est de nouveau "
                               "visible, sous surveillance.")
