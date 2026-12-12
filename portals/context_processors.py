from interactions.models import ContactRequest
from quality_control.restrictions import compte_restreint, MESSAGE_COMPTE_RESTREINT

from cms.models import Resource, Article, Opportunity
from django.utils import timezone
from datetime import timedelta

from portals.models import Notification

from missions.models import MissionApplication

def portal_state(request):

    if not request.user.is_authenticated:
        return {}

    user = request.user

    adhesion = getattr(user, "membership", None)
    profil = getattr(user, "profil_roster", None)
    member_profile = getattr(user, "member_profile", None)

    # ---------------- BADGE LOGIC ----------------
    badge_label = "Candidat" if user.role == "VISITEUR" else "Visiteur"
    badge_color = "badge-ghost"

    if adhesion and adhesion.est_membre_actif:
        badge_label = "Membre AMEE"
        badge_color = "badge-primary"

    if profil:
        if profil.statut == "SOUMIS":
            badge_label = "Candidature en cours"
            badge_color = "badge-warning"

        elif profil.statut == "REFUSE":
            badge_label = "Action requise"
            badge_color = "badge-error"

        elif profil.statut == "VALIDE":
            badge_label = "Consultant AMEE"
            badge_color = "badge-success"

    return {
        "profil_roster": profil,
        "est_membre_actif": adhesion.est_membre_actif if adhesion else False,
        "est_consultant_valide": profil and profil.statut == "VALIDE",

        # ⭐ nouveaux éléments
        "portal_badge_label": badge_label,
        "portal_badge_color": badge_color,
        "member_profile": member_profile,
    }


_MENU_POURVOYEUR = (
    ("pourvoyeur-dashboard", "tableau"),
    ("pourvoyeur_mission", "appels"), ("mission_", "appels"), ("application_", "appels"), ("detail_postulation", "appels"),
    ("pourvoyeur_mises_en_relation", "relations"),
    ("pourvoyeur_expert", "consultants"), ("pourvoyeur_demander_contact", "consultants"),
    ("pourvoyeur_invitations", "invitations"), ("relancer_consultant", "invitations"),
    ("pourvoyeur_missions_confirmees", "missions"), ("pourvoyeur_collaborations", "missions"),
    ("pourvoyeur_feedback", "retours"),
    ("messagerie_", "messagerie"), ("signalement_", "signalements"), ("ticket_", "assistance"),
    ("article_", "actualites"), ("resource", "ressources"), ("pourvoyeur_profile", "parametres"),
)


def _menu_pourvoyeur_actif(request):
    """Entrée du menu du pourvoyeur à surligner, d'après le nom de l'URL."""
    nom = getattr(getattr(request, "resolver_match", None), "url_name", "") or ""
    if nom == "pourvoyeur_missions_confirmees":
        return "missions"
    if nom == "pourvoyeur_mises_en_relation":
        return "relations"
    for prefixe, entree in _MENU_POURVOYEUR:
        if nom.startswith(prefixe):
            return entree
    return ""


_MENU_MEMBRE = (
    ("portal_dashboard", "tableau"), ("adhesion_dossier", "tableau"),
    ("consultant_missions", "missions"), ("collaboration_mission", "missions"),
    ("consultant_mission", "appels"),
    ("opportunit", "opportunites"),
    ("sollicitation", "invitations"), ("consultant_sollicitation", "invitations"),
    ("reseau_", "reseau"), ("bloques_membre", "reseau"),
    ("mises_en_contact", "relations"), ("mise_en_contact", "relations"),
    ("messagerie_", "messagerie"), ("signalement_", "signalements"), ("ticket_", "assistance"),
    ("article_", "actualites"), ("resource", "ressources"),
    ("member_profile", "profil"), ("edit_profile", "profil"), ("profil_", "profil"), ("roster_", "profil"),
    ("membership_", "profil"),
)


_MENU_GESTION = (
    ("bo_dashboard", "tableau"),
    ("bo_cms", "contenus"), ("bo_article", "contenus"), ("bo_ressource", "contenus"), ("bo_opportunit", "contenus"),
    ("bo_video", "contenus"), ("bo_corbeille", "corbeille"),
    ("bo_message", "messages"), ("bo_newsletter", "newsletter"), ("bo_mise_en_avant", "newsletter"),
    ("bo_membre", "membres"), ("bo_renvoyer_acces_membre", "membres"), ("bo_organisation", "organisations"),
    ("pourvoyeur", "pourvoyeurs"), ("valider_pourvoyeur", "pourvoyeurs"), ("refuser_pourvoyeur", "pourvoyeurs"),
    ("suspendre_pourvoyeur", "pourvoyeurs"), ("bo_renvoyer_acces_pourvoyeur", "pourvoyeurs"),
    ("bo_referentiel", "parametres"), ("bo_roster", "roster"),
    ("bo_missions", "missions"), ("bo_mission_detail", "missions"), ("bo_demander_feedback", "missions"),
    ("bo_demandes_contact", "demandes"), ("bo_signalements", "signalements"), ("bo_ticket", "tickets"),
    ("bo_incident", "incidents"), ("bo_affecter_incident", "incidents"), ("bo_statuer_incident", "incidents"),
    ("bo_feedback_detail", "incidents"), ("bo_sanction", "sanctions"),
    ("mandat_", "mandats"), ("boardmembership_", "mandats"), ("boardrole_", "fonctions"),
    ("bo_enrolement", "paiements"), ("bo_paiement", "paiements"), ("bo_enregistrer_paiement", "paiements"),
    ("bo_activation", "paiements"), ("bo_transaction", "transactions"), ("bo_tresorerie", "transactions"),
    ("bo_depense", "transactions"),
    ("bo_parametres", "parametres"), ("bo_faq", "parametres"), ("bo_courrier", "courrier"),
    ("bo_groupe_gestion", "groupe"),
)


def menu_membre(request):
    """Entrée du menu à surligner (espace membre-consultant ou gestion), d'après le nom de l'URL."""
    user = request.user
    if not user.is_authenticated or user.role == "POURVOYEUR":
        return {}
    nom = getattr(getattr(request, "resolver_match", None), "url_name", "") or ""
    if request.path.startswith("/backoffice/"):
        for prefixe, entree in _MENU_GESTION:
            if nom.startswith(prefixe):
                return {"menu_actif": entree}
        return {"menu_actif": ""}
    for prefixe, entree in _MENU_MEMBRE:
        if nom.startswith(prefixe):
            return {"menu_actif": entree}
    return {"menu_actif": ""}


def pourvoyeur_notifications(request):

    if not request.user.is_authenticated:
        return {}

    if not hasattr(request.user, "pourvoyeur_profile"):
        return {}

    since = timezone.now() - timedelta(hours=24)

    # candidatures sur missions publiques
    postulations = MissionApplication.objects.filter(
        mission__pourvoyeur=request.user,
        cree_le__gte=since
    ).count()

    # Réponses reçues aux invitations, encore non ouvertes dans les notifications.
    reponses_invitations = Notification.objects.filter(
        user=request.user, type="CONTACT_RESPONSE", is_read=False,
        url__startswith="/portals/pourvoyeur/missions/detail/",
    ).count()

    # feedback à faire (collaboration terminée)
    feedbacks_a_faire = ContactRequest.objects.filter(
        mission__pourvoyeur=request.user,
        statut="MISSION_TERMINEE",
        feedback__isnull=True
    ).count()

    # candidatures qui attendent une décision (pastille du menu « Appels à mission »)
    candidatures_a_examiner = MissionApplication.objects.filter(
        mission__pourvoyeur=request.user, mission__statut="ACTIVE", statut="EN_ATTENTE"
    ).count()

    return {
        "menu_actif": _menu_pourvoyeur_actif(request),
        "notif_candidatures": candidatures_a_examiner,
        "compte_pourvoyeur_restreint": compte_restreint(request.user),
        "raison_compte_restreint": MESSAGE_COMPTE_RESTREINT,
        "notif_invitations": reponses_invitations,
        "notif_postulations": postulations,
        "notif_collaborations": reponses_invitations,
        "notif_feedbacks": feedbacks_a_faire,
    }



def consultant_notifications(request):

    if not request.user.is_authenticated:
        return {}

    profil = getattr(request.user, "profil_roster", None)

    if not profil or profil.statut != "VALIDE":
        return {}

    since = timezone.now() - timedelta(hours=24)

    # invitations reçues
    invitations = ContactRequest.objects.filter(
        consultant=request.user,
        statut="ENVOYE",
        cree_le__gte=since
    ).count()

    # missions confirmées récemment
    missions_confirmees = ContactRequest.objects.filter(
        consultant=request.user,
        statut="MISSION_CONFIRME",
        cree_le__gte=since
    ).count()

    # feedback attendu
    feedbacks = ContactRequest.objects.filter(
        consultant=request.user,
        statut="MISSION_TERMINEE",
        feedback__isnull=True
    ).count()

    from interactions.models import DemandeContact

    mises_en_contact = DemandeContact.objects.filter(
        destinataire=request.user, statut="EN_ATTENTE"
    ).count()

    return {
        "notif_mises_en_contact": mises_en_contact,
        "notif_consultant_invitations": invitations,
        "notif_consultant_missions": missions_confirmees,
        "notif_consultant_feedbacks": feedbacks,
    }



def cms_notifications(request):

    if not request.user.is_authenticated:
        return {}

    # fenêtre "nouveau contenu"
    since = timezone.now() - timedelta(hours=24)

    new_resources = Resource.objects.visibles().filter(
        cree_le__gte=since
    ).count()

    new_events = Article.objects.visibles().filter(
        type__in=["EVENEMENT", "FORMATION","COMMUNIQUE"],
        date_publication__gte=since,
    ).count()

    new_opportunities = Opportunity.objects.visibles().filter(
        cree_le__gte=since,
    ).count()

    total_notifications = (
        new_resources +
        new_events +
        new_opportunities
    )

    return {
        "cms_new_resources": new_resources,
        "cms_new_events": new_events,
        "cms_new_opportunities": new_opportunities,
        "cms_notifications_total": total_notifications,
    }



def notifications(request):

    if request.user.is_authenticated:

        qs = Notification.objects.filter(
            user=request.user
        )

        unread = qs.filter(is_read=False).count()

        notifications = qs.order_by("-created_at")[:5]

        return {
            "notifications": notifications,
            "unread_notifications": unread
        }

    return {}


from portals.models import PourvoyeurProfile
from memberships.models import Membership
from roster.models import ConsultantProfile
from quality_control.models import IncidentReview
from tickets.services import a_traiter_par_la_gestion

def backoffice_counts(request):
    from web_public.models import MessageContact


    if not request.user.is_authenticated:
        return {}

    return {

        # Entreprises en attente validation
        "bo_new_pourvoyeurs": PourvoyeurProfile.objects.filter(
            statut_onboarding="EN_ATTENTE"
        ).count(),

        # Nouveaux membres à vérifier
        "bo_new_members": Membership.objects.filter(
           statut='EN_ATTENTE'
        ).count(),

        # Dossiers experts soumis
        "bo_new_roster": ConsultantProfile.objects.filter(
            statut="SOUMIS"
        ).count(),

        # Incidents ouverts
        "bo_open_incidents": IncidentReview.objects.filter(
            statut="OUVERT"
        ).count(),

        # Messages du formulaire de contact pas encore ouverts
        "bo_messages_recus": MessageContact.objects.filter(statut="NOUVEAU").count(),

        # Tickets d'assistance à traiter
        # (nouveaux tickets, ou dernier message venant de l'utilisateur)
        "bo_tickets_ouverts": a_traiter_par_la_gestion().count(),
    }
