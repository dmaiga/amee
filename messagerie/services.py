"""Règles de la messagerie: qui peut écrire à qui, envoi, lecture, compteurs."""
import os

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from accounts.models import User
from amee import uploads
from interactions.models import ContactRequest, DemandeContact
from interactions.services import sont_bloques, utilisateurs_bloques_ids
from messagerie.models import Conversation, Message
from quality_control.restrictions import compte_restreint

ROLES = ("CONSULTANT", "POURVOYEUR")


class MessagerieImpossible(Exception):
    """Action refusée avec un message affichable."""


def peut_utiliser(user):
    return bool(user.is_authenticated and user.is_active and user.is_active_account and user.role in ROLES)


def _accord_via_appel(a, b):
    """Une candidature reçue ou une mission confirmée vaut accord de contact entre le pourvoyeur et le consultant."""
    from missions.models import MissionApplication

    pourvoyeur, consultant = (a, b) if a.role == "POURVOYEUR" else (b, a)
    if pourvoyeur.role != "POURVOYEUR" or consultant.role != "CONSULTANT":
        return False
    if MissionApplication.objects.filter(mission__pourvoyeur=pourvoyeur, consultant=consultant).exists():
        return True
    return ContactRequest.objects.filter(
        pourvoyeur=pourvoyeur, consultant=consultant, statut__in=("MISSION_CONFIRME", "MISSION_TERMINEE")
    ).exists()


def relation_active(a, b):
    """Une mise en relation acceptée (ou un accord lié à un appel) relie les deux personnes, sans blocage."""
    if sont_bloques(a, b):
        return False
    if DemandeContact.objects.filter(
        Q(demandeur=a, destinataire=b) | Q(demandeur=b, destinataire=a), statut="ACCEPTEE"
    ).exists():
        return True
    return _accord_via_appel(a, b)


def raison_lecture_seule(user, autre):
    """Texte expliquant pourquoi `user` ne peut pas écrire à `autre`, ou chaîne vide s'il le peut."""
    if compte_restreint(user):
        return "Votre compte est restreint : vous pouvez relire vos conversations mais plus écrire."
    if not peut_utiliser(autre):
        return "Ce compte n'est plus actif : la conversation reste consultable."
    if not relation_active(user, autre):
        return "La relation avec cette personne n'est plus active : la conversation reste consultable."
    return ""


def peut_ecrire(user, autre):
    return (peut_utiliser(user) and peut_utiliser(autre) and user.pk != autre.pk
            and not compte_restreint(user) and relation_active(user, autre))


def interlocuteurs_actifs(user):
    """Personnes en relation acceptée avec `user` (hors blocages)."""
    ids = set(DemandeContact.objects.filter(demandeur=user, statut="ACCEPTEE").values_list("destinataire_id", flat=True))
    ids |= set(DemandeContact.objects.filter(destinataire=user, statut="ACCEPTEE").values_list("demandeur_id", flat=True))
    if user.role == "POURVOYEUR":
        from missions.models import MissionApplication
        ids |= set(MissionApplication.objects.filter(mission__pourvoyeur=user).values_list("consultant_id", flat=True))
        ids |= set(ContactRequest.objects.filter(
            pourvoyeur=user, statut__in=("MISSION_CONFIRME", "MISSION_TERMINEE")).values_list("consultant_id", flat=True))
    elif user.role == "CONSULTANT":
        from missions.models import MissionApplication
        ids |= set(MissionApplication.objects.filter(consultant=user).values_list("mission__pourvoyeur_id", flat=True))
        ids |= set(ContactRequest.objects.filter(
            consultant=user, statut__in=("MISSION_CONFIRME", "MISSION_TERMINEE")).values_list("pourvoyeur_id", flat=True))
    ids -= utilisateurs_bloques_ids(user)
    return User.objects.filter(pk__in=ids, is_active=True, is_active_account=True, role__in=ROLES)


def nom_affiche(user):
    """Nom d'un interlocuteur: la structure pour un pourvoyeur, le nom complet pour un consultant."""
    pourvoyeur = getattr(user, "pourvoyeur_profile", None)
    if pourvoyeur is not None:
        return pourvoyeur.nom_entreprise
    return user.get_full_name() or user.email


def conversation_entre(a, b, creer=False):
    premier, second = (a, b) if a.pk < b.pk else (b, a)
    if creer:
        return Conversation.objects.get_or_create(participant_a=premier, participant_b=second)[0]
    return Conversation.objects.filter(participant_a=premier, participant_b=second).first()


def _conversations_de(user):
    return Conversation.objects.filter(Q(participant_a=user) | Q(participant_b=user))


def nombre_non_lus(user):
    bloques = utilisateurs_bloques_ids(user)
    return (
        Message.objects.filter(conversation__in=_conversations_de(user), lu_le__isnull=True)
        .exclude(auteur=user)
        .exclude(conversation__participant_a__in=bloques)
        .exclude(conversation__participant_b__in=bloques)
        .count()
    )


def resume_conversations(user):
    """Conversations de `user` (hors blocages) avec dernier message et non lus, plus les relations sans message."""
    bloques = utilisateurs_bloques_ids(user)
    conversations = (
        _conversations_de(user)
        .exclude(participant_a__in=bloques).exclude(participant_b__in=bloques)
        .select_related("participant_a", "participant_b")
    )
    lignes, deja = [], set()
    for conversation in conversations:
        autre = conversation.interlocuteur(user)
        deja.add(autre.pk)
        dernier = conversation.messages.order_by("-cree_le", "-pk").first()
        lignes.append({
            "autre": autre, "nom": nom_affiche(autre),
            "dernier": dernier,
            "non_lus": conversation.messages.filter(lu_le__isnull=True).exclude(auteur=user).count(),
            "ouverte": peut_ecrire(user, autre),
            "raison": raison_lecture_seule(user, autre),
            "date": conversation.dernier_message_le or conversation.cree_le,
        })
    lignes.sort(key=lambda ligne: ligne["date"], reverse=True)
    sans_conversation = [
        {"autre": u, "nom": nom_affiche(u)} for u in interlocuteurs_actifs(user) if u.pk not in deja
    ]
    return lignes, sans_conversation


def choix_nouveau_message(user):
    """Toutes les relations à qui `user` peut écrire, triées par nom (pour « Nouveau message »)."""
    if compte_restreint(user):
        return []
    return sorted(({"autre": u, "nom": nom_affiche(u)} for u in interlocuteurs_actifs(user)),
                  key=lambda ligne: ligne["nom"].lower())


@transaction.atomic
def envoyer(conversation, auteur, texte="", fichier=None):
    if not conversation.a_pour_participant(auteur):
        raise MessagerieImpossible("Cette conversation ne vous concerne pas.")
    autre = conversation.interlocuteur(auteur)
    if not peut_ecrire(auteur, autre):
        raise MessagerieImpossible(
            "Votre compte est restreint : vous ne pouvez plus écrire." if compte_restreint(auteur)
            else "Vous ne pouvez plus écrire à cette personne : la relation n'est plus active."
        )
    texte = (texte or "").strip()
    if not texte and not fichier:
        raise MessagerieImpossible("Écrivez un message ou joignez un fichier.")
    nom = ""
    if fichier:
        uploads.validate_upload(fichier, uploads.MESSAGERIE)
        nom = os.path.basename(fichier.name)[:120]
    message = Message(conversation=conversation, auteur=auteur, texte=texte, nom_fichier=nom)
    if fichier:
        message.fichier = fichier
    message.save()
    conversation.dernier_message_le = message.cree_le
    conversation.save(update_fields=["dernier_message_le"])
    return message


def marquer_lus(conversation, user):
    return (
        conversation.messages.filter(lu_le__isnull=True).exclude(auteur=user).update(lu_le=timezone.now())
    )
