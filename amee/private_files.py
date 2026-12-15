"""Livraison contrôlée des fichiers privés.

Chaque dossier privé est associé à un champ de modèle et à une règle d'accès.
Un fichier absent de ce registre n'est jamais délivré.
"""
import mimetypes
import os

from django.apps import apps
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404

from amee.access import has_area_access
from amee.storage import private_storage

MEMBER_ROLES = {"MEMBER", "CONSULTANT"}


def _active(user):
    return user.is_authenticated and user.is_active and getattr(user, "is_active_account", True)


def _is_member(user):
    if not _active(user):
        return False
    if user.is_superuser or has_area_access(user, "tableau_de_bord"):
        return True
    membership = getattr(user, "membership", None)
    return user.role in MEMBER_ROLES and bool(membership and membership.est_membre_actif)


def _is_pourvoyeur(user):
    return _active(user) and user.role == "POURVOYEUR"


# --- règles: (utilisateur, objet) -> bool -------------------------------------

def _membership_doc(user, obj):
    return _active(user) and (obj.user_id == user.pk or has_area_access(user, "membres"))


def _roster_private_cv(user, obj):
    return _active(user) and (obj.user_id == user.pk or has_area_access(user, "bureau"))


def _roster_public_cv(user, obj):
    # Le CV public se débloque quand le consultant a accepté la demande de mise en relation.
    from interactions.services import pourvoyeur_a_acces

    return _roster_private_cv(user, obj) or (_is_pourvoyeur(user) and pourvoyeur_a_acces(user, obj.user))


def _mission_document(user, obj):
    if not _active(user):
        return False
    if obj.mission.pourvoyeur_id == user.pk or has_area_access(user, "bureau"):
        return True
    if not _is_member(user):
        return False
    from interactions.models import ContactRequest
    from missions.models import MissionApplication

    return (
        ContactRequest.objects.filter(mission_id=obj.mission_id, consultant=user).exists()
        or MissionApplication.objects.filter(mission_id=obj.mission_id, consultant=user).exists()
    )


def _proposition(user, obj):
    return _active(user) and (
        obj.consultant_id == user.pk
        or obj.mission.pourvoyeur_id == user.pk
        or has_area_access(user, "bureau")
    )


def _message_piece(user, obj):
    # Pièce jointe de messagerie: seulement les deux participants, jamais le Bureau, et plus après un blocage.
    from interactions.services import sont_bloques

    conversation = obj.conversation
    if not (_active(user) and conversation.a_pour_participant(user)):
        return False
    return not sont_bloques(conversation.participant_a, conversation.participant_b)


def _ticket_piece(user, obj):
    # Pièce jointe d'un ticket : le Bureau, et l'utilisateur concerné (jamais pour un ticket interne).
    from tickets.services import peut_voir

    return peut_voir(user, obj.ticket)


def _a_postule_chez(consultant, pourvoyeur):
    from missions.models import MissionApplication
    return MissionApplication.objects.filter(consultant=consultant, mission__pourvoyeur=pourvoyeur).exists()


def _avatar(user, obj):
    from interactions.services import pourvoyeur_a_acces
    from roster.models import ConsultantProfile

    # Les photos des membres du Bureau en mandat sont publiques.
    if obj.est_membre_bureau_actif:
        return True
    profil = getattr(obj, "profil_roster", None)
    if not _active(user):
        return False
    if (user.role == "POURVOYEUR" and profil
            and ConsultantProfile.visibles().filter(pk=profil.pk).exists()):
        return True
    if user.role == "POURVOYEUR" and _a_postule_chez(obj, user):
        return True  # une candidature reçue vaut accord de contact pour cet appel
    return (
        user.pk == obj.pk
        or has_area_access(user, "tableau_de_bord")
        or pourvoyeur_a_acces(user, obj)
    )


def _members_only(user, obj):
    return (not obj.reserve_aux_membres) or _is_member(user)


def _document_de_ressource(user, obj):
    return _members_only(user, obj.ressource)


def _tresorerie_only(user, obj):
    return has_area_access(user, "tresorerie")


# préfixe de dossier -> (modèle, champ, règle)
REGISTRY = {
    "adhesion/cv/": ("memberships.Membership", "cv_document", _membership_doc),
    "adhesion/diplomes/": ("memberships.Membership", "diplome_document", _membership_doc),
    "roster/cv_evaluation/": ("roster.ConsultantProfile", "cv_document", _roster_private_cv),
    "roster/public_cv/": ("roster.ConsultantProfile", "cv_public", _roster_public_cv),
    "missions/documents/": ("missions.MissionDocument", "fichier", _mission_document),
    "tickets/pieces/": ("tickets.TicketMessage", "fichier", _ticket_piece),
    "messagerie/pieces/": ("messagerie.Message", "fichier", _message_piece),
    "applications/propositions/technique/": ("missions.MissionApplication", "proposition_technique", _proposition),
    "applications/propositions/financiere/": ("missions.MissionApplication", "proposition_financiere", _proposition),
    # Préfixe le plus spécifique en premier: _rule_for() renvoie le premier préfixe qui correspond.
    "avatars/members/miniatures/": ("accounts.User", "photo_miniature", _avatar),
    "avatars/members/": ("accounts.User", "photo", _avatar),
    "cms/resources/documents/": ("cms.ResourceDocument", "fichier", _document_de_ressource),
    "cms/resources/": ("cms.Resource", "fichier", _members_only),
    "cms/opportunites/": ("cms.Opportunity", "fichier_joint", _members_only),
    # Justificatifs de trésorerie hérités de la production: aucun modèle ne les référence.
    "tresorerie/justificatifs/": (None, None, _tresorerie_only),
}

INLINE_TYPES = {"application/pdf", "image/jpeg", "image/png", "image/webp"}


def private_prefixes():
    return list(REGISTRY)


def _rule_for(name):
    for prefix, rule in REGISTRY.items():
        if name.startswith(prefix):
            return rule
    return None


def private_file(request, name):
    rule = _rule_for(name)
    if rule is None:
        raise Http404

    model_label, field, check = rule
    obj = None
    if model_label:
        model = apps.get_model(model_label)
        obj = model.objects.filter(**{field: name}).first()
        if obj is None:
            raise Http404

    if not check(request.user, obj):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        raise PermissionDenied

    storage = private_storage()
    if not storage.exists(name):
        raise Http404

    content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
    response = FileResponse(storage.open(name, "rb"), content_type=content_type)
    disposition = "inline" if content_type in INLINE_TYPES else "attachment"
    response["Content-Disposition"] = f'{disposition}; filename="{os.path.basename(name)}"'
    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"
    return response
