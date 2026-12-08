"""Sanctions des consultants et des pourvoyeurs (cahier des charges, section « Contrôle qualité »).

Principe retenu: un incident ne sanctionne pas directement. Une enquête est menée et, si elle
est confirmée, une sanction est appliquée puis suivie dans le temps par le Bureau.

- Niveau 1: avertissement et mise sous surveillance (reste visible); médiation hors système.
- Niveau 2: suspension de 1 à 3 mois, avec date de fin et levée.
- Niveau 3: suspension jusqu'à l'examen par le Conseil, qui peut prononcer le bannissement.
Le niveau suit le nombre de sanctions des 12 derniers mois de la personne visée (consultant ou pourvoyeur). La médiation, la formation et la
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

from amee.mailing import absolute_url, salutation
from amee.courrier import envoyer
from courrier.models import TypeCourrier

logger = logging.getLogger(__name__)

FENETRE_JOURS = 365  # le compteur porte sur les 12 derniers mois


def ajouter_mois(date, mois):
    index = date.month - 1 + mois
    annee, mois_cible = date.year + index // 12, index % 12 + 1
    jour = min(date.day, calendar.monthrange(annee, mois_cible)[1])
    return date.replace(year=annee, month=mois_cible, day=jour)


def _est_pourvoyeur(cible):
    return cible.role == "POURVOYEUR"


def sanctions_recentes(cible, a_la_date=None):
    from quality_control.models import Sanction

    reference = a_la_date or timezone.now()
    return Sanction.objects.filter(
        cible=cible, cree_le__gte=reference - timedelta(days=FENETRE_JOURS)
    )


def niveau_suivant(cible, a_la_date=None):
    """1 pour une première sanction sur 12 mois, 2 pour la deuxième, 3 à partir de la troisième."""
    return min(sanctions_recentes(cible, a_la_date).count() + 1, 3)


def sanction_active(cible):
    """La sanction la plus récente qui produit encore un effet, ou None."""
    from quality_control.models import Sanction

    for sanction in Sanction.objects.filter(cible=cible).order_by("-cree_le"):
        if sanction.en_cours:
            return sanction
    return None


def _prevenir(sanction, message):
    from portals.models import Notification

    cible = sanction.cible
    lien = reverse("pourvoyeur-dashboard" if _est_pourvoyeur(cible) else "roster_dashboard")
    Notification.objects.create(user=cible, type="SANCTION", message=message, url=lien)
    envoyer(
        TypeCourrier.SANCTION,
        cible.email,
        "Information sur votre compte - AMEE" if _est_pourvoyeur(cible) else "Information sur votre profil - AMEE",
        f"{salutation(cible.first_name)}\n\n{message}\n\n"
        f"Vous pouvez consulter votre situation ici : {absolute_url(lien)}\n"
        f"Pour toute question, ouvrez un ticket d'assistance auprès du Bureau de l'AMEE.\n\nL'équipe AMEE",
        utilisateur=cible,
    )


def _messages(sanction):
    """Texte adressé à la personne sanctionnée, selon son rôle (la déclaration d'origine reste confidentielle)."""
    pourvoyeur = _est_pourvoyeur(sanction.cible)
    if sanction.niveau == 1:
        if pourvoyeur:
            return ("Après enquête, un manquement a été confirmé: votre compte est placé sous surveillance. "
                    "Vous gardez l'accès à toutes les fonctions. Le Bureau vous contactera pour en discuter.")
        return ("Après enquête, un manquement a été confirmé: votre profil est placé sous surveillance. "
                "Il reste visible. Le Bureau vous contactera pour en discuter (médiation).")
    if sanction.niveau == 2:
        if pourvoyeur:
            return (f"Après enquête, un second manquement a été confirmé: votre compte est restreint pour {sanction.duree_mois} mois, "
                    f"jusqu'au {sanction.date_fin:%d/%m/%Y}. Vous ne pouvez plus publier d'appel à mission, inviter un consultant, demander de mise en relation "
                    f"ni écrire de messages pendant cette période; vous gardez l'accès à vos données.")
        return (f"Après enquête, un second manquement a été confirmé: votre profil est suspendu pour {sanction.duree_mois} mois, "
                f"jusqu'au {sanction.date_fin:%d/%m/%Y}. Il n'apparaît plus dans le roster et vous ne pouvez plus "
                f"postuler, demander de mise en relation ni écrire de messages pendant cette période.")
    if pourvoyeur:
        return ("Après enquête, un troisième manquement sur 12 mois a été confirmé: votre compte est restreint en attendant "
                "l'examen de votre situation par le Conseil, qui peut décider d'un bannissement de la plateforme.")
    return ("Après enquête, un troisième manquement sur 12 mois a été confirmé: votre profil est suspendu en attendant "
            "l'examen de votre situation par le Conseil, qui peut décider d'un bannissement du roster.")


@transaction.atomic
def appliquer(sanction):
    """Effets d'une nouvelle sanction sur la personne visée."""
    cible = sanction.cible
    maintenant = timezone.now()

    if sanction.niveau == 1:
        nouveau_statut = "SURVEILLANCE"
    elif sanction.niveau == 2:
        sanction.date_debut = maintenant
        sanction.date_fin = ajouter_mois(maintenant, sanction.duree_mois)
        sanction.save(update_fields=["date_debut", "date_fin"])
        nouveau_statut = "SUSPENDU"
    else:
        sanction.date_debut = maintenant
        sanction.save(update_fields=["date_debut"])
        nouveau_statut = "SUSPENDU"

    from workflow.transitions import transition_status
    transition_status(cible, nouveau_statut, reason=f"Sanction niveau {sanction.niveau}", field_name="statut_qualite")
    cible.save()  # le signal de comptes met aussi un consultant indisponible
    _prevenir(sanction, _messages(sanction))


def _rendre_visible(cible, statut, reason="Fin de sanction"):
    from workflow.transitions import transition_status
    transition_status(cible, statut, reason=reason, field_name="statut_qualite")
    cible.save()
    profil = getattr(cible, "profil_roster", None)
    if profil and statut != "BANNI" and not profil.est_disponible:
        profil.est_disponible = True  # il pourra se remettre indisponible depuis son espace
        profil.save(update_fields=["est_disponible"])


@transaction.atomic
def lever_suspension(sanction, automatique=False, acteur=None):
    """Fin d'une suspension de niveau 2 (échéance atteinte ou décision du Bureau)."""
    if sanction.niveau != 2 or sanction.levee_le:
        raise ValidationError("Cette suspension n'est pas en cours.")
    sanction.levee_le = timezone.now()
    sanction.save(update_fields=["levee_le"])
    cible = sanction.cible
    if cible.statut_qualite == "SUSPENDU":
        _rendre_visible(cible, "NORMAL", reason="Suspension arrivée à échéance" if automatique else "Suspension levée")
        _prevenir(sanction, "Votre suspension est terminée: vos restrictions sont levées." if _est_pourvoyeur(cible)
                  else "Votre suspension est terminée: votre profil est de nouveau visible dans le roster.")
    sanction.incident.journaliser(None if automatique else acteur, "SUSPENSION_LEVEE",
                                  "À l'échéance" if automatique else "Décision du Bureau")
    return sanction


def lever_suspensions_echues(maintenant=None):
    """Lève toutes les suspensions dont la date de fin est passée. Renvoie le nombre de levées."""
    from quality_control.models import Sanction

    maintenant = maintenant or timezone.now()
    echues = Sanction.objects.filter(niveau=2, levee_le__isnull=True, date_fin__lte=maintenant)
    n = 0
    for sanction in echues.select_related("cible"):
        lever_suspension(sanction, automatique=True)
        n += 1
    return n


@transaction.atomic
def enregistrer_mediation(sanction, date, commentaire, acteur=None):
    if sanction.niveau != 1:
        raise ValidationError("La médiation concerne les avertissements (niveau 1).")
    if not commentaire.strip():
        raise ValidationError("Un commentaire est obligatoire (ce qui a été convenu, formation proposée...).")
    sanction.mediation_le = date
    sanction.mediation_commentaire = commentaire.strip()
    sanction.save(update_fields=["mediation_le", "mediation_commentaire"])
    sanction.incident.journaliser(acteur, "MEDIATION", f"Le {date:%d/%m/%Y}")


@transaction.atomic
def enregistrer_decision_conseil(sanction, decision, date, commentaire, acteur=None):
    """Trace de la décision du Conseil (prise hors système) et son effet sur la personne visée."""
    if sanction.niveau != 3 or sanction.decision_conseil:
        raise ValidationError("Aucun examen du Conseil en attente pour cette sanction.")
    if decision not in dict(sanction.DECISIONS_CONSEIL):
        raise ValidationError("Décision du Conseil inconnue.")
    if not commentaire.strip():
        raise ValidationError("Un commentaire est obligatoire.")

    sanction.decision_conseil = decision
    sanction.date_conseil = date
    sanction.commentaire_conseil = commentaire.strip()
    sanction.save(update_fields=["decision_conseil", "date_conseil", "commentaire_conseil"])

    cible = sanction.cible
    pourvoyeur = _est_pourvoyeur(cible)
    if decision == "BANNISSEMENT":
        from workflow.transitions import transition_status
        transition_status(cible, "BANNI", reason="Décision de bannissement du Conseil", field_name="statut_qualite")
        if pourvoyeur:
            cible.is_active_account = False  # plus de connexion à la plateforme
        cible.save()
        _prevenir(sanction, "Après examen, le Conseil a décidé de votre bannissement de la plateforme de l'AMEE." if pourvoyeur
                  else "Après examen, le Conseil a décidé de votre bannissement du roster de l'AMEE.")
    else:
        _rendre_visible(cible, "SURVEILLANCE", reason="Décision de réintégration du Conseil")
        _prevenir(sanction, "Après examen, le Conseil n'a pas prononcé de bannissement: vos restrictions sont levées, "
                            "votre compte reste sous surveillance." if pourvoyeur
                  else "Après examen, le Conseil n'a pas prononcé de bannissement: votre profil est de nouveau "
                       "visible, sous surveillance.")
    sanction.incident.journaliser(acteur, "DECISION_CONSEIL", dict(sanction.DECISIONS_CONSEIL)[decision])
