"""E-mails du cycle de vie d'une mission: confirmation, puis demande de retour d'expérience."""
from django.urls import reverse

from amee.mailing import absolute_url, salutation
from amee.courrier import envoyer
from courrier.models import TypeCourrier


def _nom_pourvoyeur(pourvoyeur):
    profil = getattr(pourvoyeur, "pourvoyeur_profile", None)
    return profil.nom_entreprise if profil else (pourvoyeur.get_full_name() or pourvoyeur.email)


def envoyer_mission_confirmee(contact):
    """Prévient chacune des deux parties que la mission démarre, avec l'interlocuteur à joindre.

    L'acceptation de l'invitation par le consultant vaut accord pour partager ses coordonnées
    avec le pourvoyeur, comme l'annonce la fenêtre d'acceptation."""
    mission, pourvoyeur, consultant = contact.mission, contact.pourvoyeur, contact.consultant
    nom_pourvoyeur, nom_consultant = _nom_pourvoyeur(pourvoyeur), consultant.get_full_name() or consultant.email
    duree = f"{mission.duree_estimee_jours} jours" if mission.duree_estimee_jours else "non précisée"
    resume = (
        f"Appel à mission : {mission.titre}\n"
        f"Domaine : {mission.domaine}\n"
        f"Durée estimée : {duree}\n"
    )
    messagerie = absolute_url(reverse("messagerie_liste"))
    suite = (
        f"Vous pouvez échanger directement ou depuis la messagerie de la plateforme : {messagerie}\n\n"
        "Bonne mission !\nL'équipe AMEE"
    )

    envois = (
        (pourvoyeur, f"{nom_consultant} a accepté votre invitation : la mission « {mission.titre} » est confirmée.",
         f"Consultant : {nom_consultant} ({consultant.email})"),
        (consultant, f"Vous avez accepté l'invitation de {nom_pourvoyeur} : la mission « {mission.titre} » est confirmée.",
         f"Pourvoyeur d'emploi : {nom_pourvoyeur} ({pourvoyeur.email})"),
    )
    for destinataire, phrase, interlocuteur in envois:
        corps = (
            f"{salutation(destinataire.first_name)}\n\n{phrase}\n\n"
            f"{resume}\nVotre interlocuteur\n{interlocuteur}\n\n{suite}"
        )
        envoyer(
            TypeCourrier.MISSION_CONFIRMEE, destinataire.email, f"Mission confirmée : {mission.titre} - AMEE", corps,
            utilisateur=destinataire, reference=f"mission-confirmee:{contact.pk}:{destinataire.pk}",
        )


def envoyer_demande_feedback(contact):
    """Invite le pourvoyeur à évaluer la mission terminée. Renvoie True si l'e-mail est parti."""
    pourvoyeur, mission = contact.pourvoyeur, contact.mission
    lien = absolute_url(reverse("pourvoyeur_feedback", args=[contact.pk]))
    corps = (
        f"{salutation(pourvoyeur.first_name or getattr(getattr(pourvoyeur, 'pourvoyeur_profile', None), 'nom_contact', ''))}\n\n"
        f"La mission « {mission.titre} » est terminée. Votre retour (une note et un commentaire) "
        f"aide l'AMEE à garantir la qualité du réseau et reste confidentiel pour le consultant.\n\n"
        f"Donner mon retour : {lien}\n\n"
        f"Un problème sérieux s'est produit pendant la mission ? Signalez-le au Bureau depuis la fiche de la mission.\n\n"
        f"L'équipe AMEE"
    )
    return envoyer(
        TypeCourrier.DEMANDE_RETOUR, pourvoyeur.email, f"Évaluez la mission « {mission.titre} » - AMEE", corps,
        utilisateur=pourvoyeur, reference=f"demande-retour:{contact.pk}",
    )
