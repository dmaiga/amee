"""Point d'entrée unique pour envoyer un e-mail de la plateforme.

Deux canaux, fixés une fois pour toutes par le catalogue `CANAUX`:

- **IMMEDIAT**: l'e-mail part dans la requête et n'est jamais écrit en base. Réservé à ce qui porte un
  lien secret (jeton de confirmation ou de mot de passe, qu'on ne recopie pas en base), à ce dont la
  personne attend le résultat à l'écran, et au cas « compte déjà existant », qui doit répondre aussi
  lentement qu'une inscription normale (sinon le temps de réponse révèle quelles adresses ont un compte).
- **DIFFERE**: l'e-mail est déposé dans `courrier.EmailEnFile` et part au prochain passage de la commande
  `envoyer_courrier_en_file`, dans la limite du lot et du plafond horaire.

Un type absent du catalogue est refusé: impossible d'envoyer un e-mail non classé.
"""
import logging
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from amee.mailing import send_mail_logged
from courrier.models import EmailEnFile, TypeCourrier

logger = logging.getLogger(__name__)

IMMEDIAT = "IMMEDIAT"
DIFFERE = "DIFFERE"

T = TypeCourrier
CANAUX = {
    T.CONFIRMATION_INSCRIPTION: IMMEDIAT,
    T.ACCES_MOT_DE_PASSE: IMMEDIAT,
    T.REINITIALISATION_MOT_DE_PASSE: IMMEDIAT,
    T.NEWSLETTER_CONFIRMATION: IMMEDIAT,
    T.CONTACT_SITE: IMMEDIAT,
    T.COMPTE_EXISTANT: IMMEDIAT,
    T.ADHESION_ENREGISTREE: DIFFERE,
    T.MISE_EN_RELATION_DEMANDEE: DIFFERE,
    T.MISE_EN_RELATION_REPONSE: DIFFERE,
    T.MISSION_CONFIRMEE: DIFFERE,
    T.DEMANDE_RETOUR: DIFFERE,
    T.INCIDENT_AFFECTE: DIFFERE,
    T.TICKET: DIFFERE,
    T.SANCTION: DIFFERE,
}

MAX_TENTATIVES = 5
# Attente avant la tentative suivante, selon le nombre de tentatives déjà faites (1re, 2e, 3e, 4e).
ATTENTES = (timedelta(minutes=5), timedelta(minutes=30), timedelta(hours=2), timedelta(hours=12))


def canal(type_courrier):
    try:
        return CANAUX[type_courrier]
    except KeyError:
        raise ValueError(f"Type d'e-mail non classé : {type_courrier!r}. Ajoutez-le à amee.courrier.CANAUX.") from None


def envoyer(type_courrier, destinataire, sujet, corps, utilisateur=None, reference=None, reply_to=None, bcc=None):
    """Envoie ou dépose un e-mail selon le canal de son type. Renvoie True si c'est fait (envoyé ou déposé).

    Canal immédiat: renvoie le succès de l'envoi, l'appelant peut afficher une erreur à l'écran.
    Canal différé: renvoie True au dépôt; `reference` rend le dépôt idempotent (un second dépôt avec la
    même référence ne crée rien, même sans avoir envoyé le premier). `reply_to` et `bcc` (copie cachée) ne valent que pour l'immédiat.
    """
    if canal(type_courrier) == IMMEDIAT:
        return send_mail_logged(sujet, corps, destinataire, reply_to=reply_to, bcc=bcc)

    donnees = dict(
        type=type_courrier, destinataire=destinataire, sujet=sujet, corps=corps,
        utilisateur=utilisateur, prochain_essai_le=timezone.now(),
    )
    if reference is None:
        EmailEnFile.objects.create(**donnees)
        return True
    try:
        # Savepoint: un doublon ne doit pas casser la transaction de l'appelant (signal, vue).
        with transaction.atomic():
            EmailEnFile.objects.create(reference=reference, **donnees)
    except IntegrityError:
        logger.info("E-mail déjà déposé (référence %s), ignoré.", reference)
    return True


def _attente_apres(tentatives):
    return ATTENTES[min(tentatives, len(ATTENTES)) - 1]


def traiter_la_file(lot=None, dry_run=False, maintenant=None):
    """Envoie au plus un lot d'e-mails dus. Renvoie (envoyes, echecs, restants).

    - sortie immédiate, avec une seule requête, quand rien n'est dû;
    - le lot est réduit pour ne pas dépasser le plafond horaire de l'hébergeur (e-mails déjà envoyés
      par la file dans la dernière heure déduits);
    - `select_for_update(skip_locked)`: deux passages qui se chevauchent ne prennent jamais le même e-mail;
    - une erreur d'envoi ne bloque pas le reste du lot; au bout de `MAX_TENTATIVES`, l'e-mail passe en ÉCHEC.
    """
    from django.core.mail import get_connection, send_mail

    from web_public.models import ParametresAssociation

    maintenant = maintenant or timezone.now()
    dus = EmailEnFile.objects.filter(statut=EmailEnFile.Statut.EN_ATTENTE, prochain_essai_le__lte=maintenant)
    if not dus.exists():
        return 0, 0, 0

    params = ParametresAssociation.charger()
    taille = lot or params.courrier_taille_lot
    partis_cette_heure = EmailEnFile.objects.filter(
        statut=EmailEnFile.Statut.ENVOYE, envoye_le__gt=maintenant - timedelta(hours=1)
    ).count()
    taille = max(0, min(taille, params.courrier_plafond_heure - partis_cette_heure))
    if dry_run:
        return min(taille, dus.count()), 0, max(0, dus.count() - taille)

    envoyes = echecs = 0
    if taille:
        with transaction.atomic():
            a_envoyer = list(dus.select_for_update(skip_locked=True)[:taille])
            connexion = get_connection()
            try:
                for mail in a_envoyer:
                    mail.tentatives += 1
                    try:
                        send_mail(mail.sujet, mail.corps, None, [mail.destinataire], connection=connexion, fail_silently=False)
                    except Exception as erreur:
                        logger.exception("Échec d'envoi (file) de l'e-mail « %s » à %s", mail.sujet, mail.destinataire)
                        mail.derniere_erreur = f"{type(erreur).__name__}: {erreur}"[:500]
                        if mail.tentatives >= MAX_TENTATIVES:
                            mail.statut = EmailEnFile.Statut.ECHEC  # corps gardé: « Remettre en file » en a besoin
                            echecs += 1
                        else:
                            mail.prochain_essai_le = maintenant + _attente_apres(mail.tentatives)
                    else:
                        mail.statut = EmailEnFile.Statut.ENVOYE
                        mail.envoye_le = timezone.now()
                        mail.corps = ""
                        mail.derniere_erreur = ""
                        envoyes += 1
                    mail.save(update_fields=["statut", "tentatives", "derniere_erreur", "prochain_essai_le", "envoye_le", "corps"])
            finally:
                try:
                    connexion.close()
                except Exception:  # pragma: no cover - la fermeture ne doit rien casser
                    pass
    restants = EmailEnFile.objects.filter(statut=EmailEnFile.Statut.EN_ATTENTE).count()
    return envoyes, echecs, restants
