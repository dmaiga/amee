"""Lettre d'information de l'AMEE.

Abonnement avec double confirmation (lien envoyé par email), désabonnement par lien dans chaque
envoi, envoi par édition (résumé des publications depuis la dernière édition) avec reprise
possible si l'envoi est interrompu.
"""
import logging
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.core.mail import EmailMessage, get_connection
from django.urls import reverse
from django.utils import timezone
from django.utils.html import strip_tags

from amee.mailing import absolute_url
from cms.models import Article, Opportunity
from web_public.models import AbonneNewsletter, EditionNewsletter, EnvoiNewsletter

logger = logging.getLogger(__name__)

DELAI_RENVOI_CONFIRMATION = timedelta(minutes=10)
FENETRE_PREMIERE_EDITION = timedelta(days=30)


# ---------------------------------------------------------------------------
# Abonnement
# ---------------------------------------------------------------------------

def lien_confirmation(abonne):
    return absolute_url(reverse("newsletter_confirmer", args=[abonne.jeton]))


def lien_desabonnement(abonne):
    return absolute_url(reverse("newsletter_desabonner", args=[abonne.jeton]))


@transaction.atomic
def demander_abonnement(email, langue="fr"):
    """Enregistre la demande. Renvoie l'abonné à qui envoyer l'email de confirmation, ou None
    (déjà confirmé, ou confirmation envoyée à l'instant): le visiteur ne voit jamais la différence."""
    email = email.strip().lower()
    maintenant = timezone.now()
    abonne, cree = AbonneNewsletter.objects.get_or_create(email=email, defaults={"langue": langue})

    if abonne.statut == "CONFIRME":
        return None

    if abonne.statut == "DESABONNE":  # nouveau consentement, donc nouvelle confirmation
        from workflow.transitions import transition_status
        transition_status(abonne, "EN_ATTENTE", reason="Nouveau consentement")
        abonne.desabonne_le = None

    if (not cree and abonne.confirmation_envoyee_le
            and maintenant - abonne.confirmation_envoyee_le < DELAI_RENVOI_CONFIRMATION):
        abonne.save()
        return None

    abonne.consentement_le = maintenant
    abonne.confirmation_envoyee_le = maintenant
    abonne.save()
    return abonne


def envoyer_confirmation(abonne):
    message = EmailMessage(
        subject="Confirmez votre abonnement à la lettre d'information de l'AMEE",
        body=(
            "Bonjour,\n\n"
            "Vous avez demandé à recevoir la lettre d'information de l'AMEE (actualités, appels d'offres, événements).\n\n"
            f"Pour confirmer votre abonnement, cliquez sur ce lien :\n{lien_confirmation(abonne)}\n\n"
            "Si vous n'êtes pas à l'origine de cette demande, ignorez simplement cet email: "
            "vous ne recevrez rien.\n\nL'équipe AMEE"
        ),
        to=[abonne.email],
    )
    try:
        message.send(fail_silently=False)
    except Exception:
        logger.exception("Échec d'envoi de la confirmation de newsletter à %s", abonne.email)
        return False
    return True


@transaction.atomic
def confirmer(jeton):
    abonne = AbonneNewsletter.objects.filter(jeton=jeton).first()
    if abonne is None:
        return None
    if abonne.statut != "CONFIRME":
        from workflow.transitions import transition_status
        transition_status(abonne, "CONFIRME", reason="Confirmation par lien email")
        abonne.confirme_le = timezone.now()
        abonne.desabonne_le = None
        abonne.save()
    return abonne


@transaction.atomic
def desabonner(jeton):
    abonne = AbonneNewsletter.objects.filter(jeton=jeton).first()
    if abonne is None:
        return None
    if abonne.statut != "DESABONNE":
        from workflow.transitions import transition_status
        transition_status(abonne, "DESABONNE", reason="Désabonnement par lien")
        abonne.desabonne_le = timezone.now()
        abonne.save()
    return abonne


# ---------------------------------------------------------------------------
# Éditions et envoi
# ---------------------------------------------------------------------------

def contenu_depuis(debut):
    """Publications publiques depuis `debut`: (articles, offres)."""
    maintenant = timezone.now()
    articles = Article.objects.filter(publie=True, date_publication__gt=debut, date_publication__lte=maintenant).order_by("-date_publication")
    offres = Opportunity.objects.filter(
        publie=True, reserve_aux_membres=False, cree_le__gt=debut,
    ).order_by("-cree_le")
    return list(articles), list(offres)


def corps_edition(articles, offres):
    lignes = ["Voici les nouveautés publiées par l'AMEE.", ""]
    if articles:
        lignes.append("ACTUALITÉS")
        for a in articles:
            lignes.append(f"- {a.titre}")
            lignes.append(f"  {absolute_url(reverse('pub_article_detail', args=[a.slug]))}")
        lignes.append("")
    if offres:
        lignes.append("OPPORTUNITÉS")
        for o in offres:
            echeance = f" (avant le {o.date_limite:%d/%m/%Y})" if o.date_limite else ""
            lignes.append(f"- {o.titre}{echeance}")
            lignes.append(f"  {absolute_url(reverse('pub_opportunity_detail', args=[o.pk]))}")
        lignes.append("")
    return "\n".join(lignes).rstrip()


def preparer_edition(sujet=None):
    """Édition en cours à reprendre, sinon nouvelle édition s'il y a du nouveau, sinon None."""
    en_cours = EditionNewsletter.objects.filter(terminee_le__isnull=True).first()
    if en_cours:
        return en_cours

    derniere = EditionNewsletter.objects.first()
    debut = derniere.cree_le if derniere else timezone.now() - FENETRE_PREMIERE_EDITION
    articles, offres = contenu_depuis(debut)
    if not articles and not offres:
        return None
    return EditionNewsletter.objects.create(
        sujet=sujet or f"Lettre d'information de l'AMEE - {timezone.now():%d/%m/%Y}",
        corps=corps_edition(articles, offres),
        periode_debut=debut,
    )


def message_pour(edition, abonne):
    desinscription = lien_desabonnement(abonne)
    corps = (
        f"{edition.corps}\n\n--\n"
        f"Vous recevez cet email parce que vous êtes abonné à la lettre d'information de l'AMEE.\n"
        f"Se désabonner : {desinscription}\n"
    )
    return EmailMessage(
        subject=edition.sujet,
        body=corps,
        to=[abonne.email],
        headers={
            "List-Unsubscribe": f"<{desinscription}>",
            "List-Unsubscribe-Post": "List-Unsubscribe=One-Click",
        },
    )


def envoyer_edition(edition, lot_max=None, dry_run=False):
    """Envoie l'édition aux abonnés confirmés qui ne l'ont pas encore reçue.

    Renvoie (envoyes, echecs, restants). `lot_max` limite le nombre d'envois du passage (limites
    d'un hébergeur mutualisé): le reste partira au prochain passage. L'édition est terminée quand
    tous les abonnés confirmés l'ont reçue.
    """
    deja = EnvoiNewsletter.objects.filter(edition=edition).values_list("abonne_id", flat=True)
    destinataires = AbonneNewsletter.objects.filter(statut="CONFIRME").exclude(pk__in=list(deja)).order_by("pk")
    total = destinataires.count()
    if lot_max:
        destinataires = destinataires[:lot_max]

    if dry_run:
        return len(destinataires), 0, total - len(destinataires)

    envoyes = echecs = 0
    connexion = get_connection()
    for abonne in destinataires:
        message = message_pour(edition, abonne)
        message.connection = connexion
        try:
            message.send(fail_silently=False)
        except Exception:
            echecs += 1
            logger.exception("Échec d'envoi de la newsletter à %s", abonne.email)
            continue
        EnvoiNewsletter.objects.create(edition=edition, abonne=abonne)
        envoyes += 1

    restants = total - envoyes
    if restants == 0 and echecs == 0:
        edition.terminee_le = timezone.now()
        edition.save(update_fields=["terminee_le"])
    return envoyes, echecs, restants
