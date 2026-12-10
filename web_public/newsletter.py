"""Lettre d'information de l'AMEE.

Abonnement immédiat (pas d'e-mail de confirmation), désabonnement par lien dans chaque envoi.

Deux sortes d'envois, un seul circuit (la commande `envoyer_newsletter`, planifiée toutes les 15 minutes) :
- « Nouveautés » : quand de nouvelles publications paraissent sur le site (datées du jour de départ ou après),
  les abonnés en sont informés dans un seul e-mail ; chaque publication est marquée « annoncée » et ne repart jamais ;
- « Mise en avant » : le Bureau choisit un ou plusieurs contenus, même anciens, et les envoie aux abonnés.
Chaque envoi se fait par lots, avec reprise possible sans doubler personne si l'envoi est interrompu.
"""
import logging
from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.db import transaction
from django.db.models import Q
from django.template.defaultfilters import linebreaksbr
from django.utils.html import escape, strip_tags
from django.utils.text import Truncator

from django.urls import reverse
from django.utils import timezone

from amee.mailing import absolute_url
from cms.models import Article, Opportunity
from web_public.models import AbonneNewsletter, EditionNewsletter, EnvoiNewsletter

logger = logging.getLogger(__name__)



# ---------------------------------------------------------------------------
# Abonnement
# ---------------------------------------------------------------------------

def lien_desabonnement(abonne):
    return absolute_url(reverse("newsletter_desabonner", args=[abonne.jeton]))


@transaction.atomic
def abonner(email, langue="fr"):
    """Inscrit l'adresse tout de suite : la personne qui remplit le formulaire est abonnée, sans e-mail de
    confirmation. Idempotent (une adresse déjà abonnée reste telle quelle). Une adresse désabonnée, ou restée
    « en attente » d'une ancienne confirmation, redevient abonnée : c'est une nouvelle demande volontaire."""
    email = email.strip().lower()
    maintenant = timezone.now()
    abonne, cree = AbonneNewsletter.objects.get_or_create(
        email=email,
        defaults={"langue": langue, "statut": "CONFIRME", "consentement_le": maintenant, "confirme_le": maintenant},
    )
    if cree or abonne.statut == "CONFIRME":
        return abonne
    from workflow.transitions import transition_status
    transition_status(abonne, "CONFIRME", reason="Nouvelle inscription")
    abonne.consentement_le = maintenant
    abonne.confirme_le = maintenant
    abonne.desabonne_le = None
    abonne.save()
    return abonne


@transaction.atomic
def confirmer(jeton):
    """Anciens liens de confirmation déjà envoyés : ils continuent de fonctionner."""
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
# Composition : nouveautés (automatique) et mise en avant (choisie par le Bureau)
# ---------------------------------------------------------------------------

def date_de_depart():
    """Aucune publication datée avant ce jour n'est annoncée automatiquement (NEWSLETTER_A_PARTIR_DU)."""
    jour = settings.NEWSLETTER_A_PARTIR_DU
    if isinstance(jour, str):
        jour = date.fromisoformat(jour)
    return timezone.make_aware(datetime.combine(jour, time.min))


def _articles_a_annoncer():
    return Article.objects.visibles().filter(newsletter_le__isnull=True, date_publication__gte=date_de_depart())


def _offres_a_annoncer():
    depart = date_de_depart()
    return Opportunity.objects.visibles().filter(newsletter_le__isnull=True, reserve_aux_membres=False).filter(
        Q(date_publication__gte=depart) | Q(date_publication__isnull=True, cree_le__gte=depart)
    )


def _date_de(objet):
    return getattr(objet, "date_publication", None) or objet.cree_le


def publications_a_annoncer():
    """Publications visibles qui n'ont pas encore été annoncées aux abonnés et sont datées d'après le jour de départ."""
    return list(_articles_a_annoncer().order_by("-date_publication")), list(_offres_a_annoncer().order_by("-cree_le"))


def pret_a_envoyer(articles, offres, maintenant=None):
    """Faut-il envoyer maintenant ? Oui quand la publication la plus récente a attendu le délai de regroupement
    (plusieurs publications proches partent dans un seul e-mail), ou quand la plus ancienne attend depuis trop longtemps."""
    maintenant = maintenant or timezone.now()
    dates = [_date_de(o) for o in list(articles) + list(offres)]
    if not dates:
        return False
    regroupement = timedelta(minutes=settings.NEWSLETTER_DELAI_REGROUPEMENT_MIN)
    attente_max = timedelta(hours=settings.NEWSLETTER_ATTENTE_MAX_H)
    return maintenant - max(dates) >= regroupement or maintenant - min(dates) >= attente_max


def _resume(texte, longueur=200):
    return Truncator(strip_tags(texte or "")).chars(longueur).strip()


def elements_de(articles, offres):
    elements = []
    for a in articles:
        elements.append({
            "type": "Actualité", "titre": a.titre, "resume": _resume(a.contenu),
            "url": absolute_url(reverse("pub_article_detail", args=[a.slug])),
        })
    for o in offres:
        echeance = f"À candidater avant le {o.date_limite:%d/%m/%Y}" if o.date_limite else ""
        elements.append({
            "type": "Opportunité", "titre": o.titre, "resume": echeance or _resume(o.description),
            "url": absolute_url(reverse("pub_opportunity_detail", args=[o.pk])),
        })
    return elements


def corps_texte(elements, introduction=""):
    """Version texte de l'e-mail (secours des messageries sans HTML) ; la version HTML montre des liens cliquables."""
    lignes = [introduction.strip() if introduction else "Voici les nouveautés publiées par l'AMEE.", ""]
    for element in elements:
        lignes.append(f"{element['type'].upper()} : {element['titre']}")
        if element["resume"]:
            lignes.append(f"  {element['resume']}")
        lignes.append(f"  {element['url']}")
        lignes.append("")
    return "\n".join(lignes).rstrip()


def _marquer_annoncees(articles, offres):
    maintenant = timezone.now()
    Article.objects.filter(pk__in=[a.pk for a in articles], newsletter_le__isnull=True).update(newsletter_le=maintenant)
    Opportunity.objects.filter(pk__in=[o.pk for o in offres], newsletter_le__isnull=True).update(newsletter_le=maintenant)


def editions_en_cours():
    """Envois commencés et pas terminés, le plus ancien d'abord (un brouillon de mise en avant n'en fait pas partie)."""
    return (EditionNewsletter.objects.filter(terminee_le__isnull=True)
            .exclude(origine=EditionNewsletter.MANUELLE, envoi_demande_le__isnull=True).order_by("cree_le"))


@transaction.atomic
def preparer_edition(sujet=None, maintenant=None):
    """Envoi à poursuivre ; sinon, édition de nouveautés si des publications attendent d'être annoncées ; sinon None.

    Les publications sont marquées « annoncées » au moment où l'édition est composée : elles ne repartent jamais,
    quoi qu'il arrive ensuite à l'envoi (panne, reprise au passage suivant).
    """
    en_cours = editions_en_cours().first()
    if en_cours:
        return en_cours

    articles, offres = publications_a_annoncer()
    if not pret_a_envoyer(articles, offres, maintenant):
        return None
    elements = elements_de(articles, offres)
    edition = EditionNewsletter.objects.create(
        sujet=sujet or (f"Nouveau sur le site de l'AMEE : {(articles or offres)[0].titre}"[:190] if len(elements) == 1
                        else f"Les nouveautés de l'AMEE - {timezone.now():%d/%m/%Y}"),
        elements=elements, corps=corps_texte(elements), periode_debut=timezone.now(),
    )
    _marquer_annoncees(articles, offres)
    return edition


# ---------------------------------------------------------------------------
# Mise en avant d'un contenu choisi par le Bureau (même ancien)
# ---------------------------------------------------------------------------

def choix_publications(limite=60, inclure_articles=(), inclure_offres=()):
    """Contenus proposés à la mise en avant : ([(id, titre, date)] actualités, [(id, titre, date)] offres publiques).
    Les contenus demandés explicitement sont toujours dans la liste, même anciens."""
    articles = list(Article.objects.visibles().order_by("-date_publication")[:limite])
    offres = list(Opportunity.objects.visibles().filter(reserve_aux_membres=False).order_by("-cree_le")[:limite])
    for base, deja, ajouts in (
        (Article.objects.visibles(), articles, inclure_articles),
        (Opportunity.objects.visibles().filter(reserve_aux_membres=False), offres, inclure_offres),   # jamais un contenu réservé aux membres
    ):
        presents = {o.pk for o in deja}
        deja.extend(base.filter(pk__in=[i for i in ajouts if i not in presents]))
    return ([(a.pk, a.titre, _date_de(a)) for a in articles], [(o.pk, o.titre, _date_de(o)) for o in offres])


def composer_mise_en_avant(edition):
    """Recompose le message : texte du Bureau, puis les contenus choisis avec leur lien."""
    articles = list(Article.objects.visibles().filter(pk__in=edition.articles_choisis).order_by("-date_publication"))
    offres = list(Opportunity.objects.visibles().filter(pk__in=edition.offres_choisies, reserve_aux_membres=False))
    edition.elements = elements_de(articles, offres)
    edition.corps = corps_texte(edition.elements, edition.introduction)
    return edition


@transaction.atomic
def demander_envoi(edition, lot_immediat=25):
    """Lance la mise en avant : un premier lot part tout de suite, le reste au passage de `envoyer_newsletter`.
    Les contenus qui n'avaient jamais été annoncés le sont désormais (ils ne repartiront pas en « nouveautés»).
    Renvoie (envoyes, echecs, restants)."""
    if edition.etat != EditionNewsletter.BROUILLON:
        raise ValueError("Cet envoi est déjà lancé.")
    edition.envoi_demande_le = timezone.now()
    edition.save(update_fields=["envoi_demande_le"])
    _marquer_annoncees(
        Article.objects.filter(pk__in=edition.articles_choisis), Opportunity.objects.filter(pk__in=edition.offres_choisies),
    )
    return envoyer_edition(edition, lot_max=lot_immediat)


def envoyer_test(edition, destinataire):
    """Message de test à une seule adresse (jamais enregistré comme envoi)."""
    mail = construire_message(edition, None, destinataire, sujet=f"[TEST] {edition.sujet}")
    mail.send(fail_silently=False)


# ---------------------------------------------------------------------------
# Message : texte + HTML avec liens cliquables
# ---------------------------------------------------------------------------

def html_edition(edition, desinscription=None):
    vert = "#297F29"
    paragraphes = ""
    if edition.introduction:
        paragraphes = f'<p style="margin:0 0 20px;font-size:16px;line-height:1.6;">{linebreaksbr(escape(edition.introduction))}</p>'
    blocs = []
    for e in edition.elements:
        resume = f'<p style="margin:6px 0 0;font-size:15px;line-height:1.5;color:#44514a;">{escape(e["resume"])}</p>' if e.get("resume") else ""
        blocs.append(
            '<div style="margin:0 0 22px;padding:0 0 18px;border-bottom:1px solid #dfe6dc;">'
            f'<p style="margin:0 0 4px;font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:{vert};font-weight:700;">{escape(e["type"])}</p>'
            f'<a href="{escape(e["url"])}" style="font-size:19px;line-height:1.35;font-weight:700;color:#1c2923;text-decoration:none;">{escape(e["titre"])}</a>'
            f"{resume}"
            f'<p style="margin:10px 0 0;"><a href="{escape(e["url"])}" style="color:{vert};font-weight:700;text-decoration:none;">Lire la suite &rarr;</a></p>'
            "</div>"
        )
    if not edition.elements and not paragraphes:   # envois créés avant les éléments structurés
        paragraphes = f'<p style="font-size:16px;line-height:1.6;">{linebreaksbr(escape(edition.corps))}</p>'
    pied = (
        'Vous recevez cet e-mail parce que vous êtes abonné à la lettre d\'information de l\'AMEE.'
        + (f' <a href="{escape(desinscription)}" style="color:#44514a;">Se désabonner</a>' if desinscription else "")
    )
    return (
        '<!DOCTYPE html><html><body style="margin:0;background:#f4f6f2;font-family:Arial,Helvetica,sans-serif;color:#1c2923;">'
        '<div style="max-width:620px;margin:0 auto;background:#ffffff;">'
        f'<div style="background:{vert};color:#ffffff;padding:18px 24px;font-size:20px;font-weight:700;">AMEE'
        '<span style="font-weight:400;font-size:14px;"> · Lettre d\'information</span></div>'
        f'<div style="padding:24px;">{paragraphes}{"".join(blocs)}</div>'
        f'<div style="padding:16px 24px;font-size:12px;line-height:1.5;color:#44514a;background:#f4f6f2;">{pied}</div>'
        "</div></body></html>"
    )


def construire_message(edition, abonne, destinataire=None, sujet=None):
    desinscription = lien_desabonnement(abonne) if abonne else None
    texte = edition.corps + "\n\n--\n"
    if desinscription:
        texte += (
            "Vous recevez cet email parce que vous êtes abonné à la lettre d'information de l'AMEE.\n"
            f"Se désabonner : {desinscription}\n"
        )
    else:
        texte += "Ceci est un message de test : les abonnés n'ont rien reçu.\n"
    en_tetes = {}
    if desinscription:
        en_tetes = {"List-Unsubscribe": f"<{desinscription}>", "List-Unsubscribe-Post": "List-Unsubscribe=One-Click"}
    mail = EmailMultiAlternatives(
        subject=sujet or edition.sujet, body=texte, to=[destinataire or abonne.email], headers=en_tetes,
    )
    mail.attach_alternative(html_edition(edition, desinscription), "text/html")
    return mail


def message_pour(edition, abonne):
    return construire_message(edition, abonne)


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
