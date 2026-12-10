from django.core.exceptions import ValidationError
from django.db import transaction
from django.contrib.contenttypes.models import ContentType

from .models import StatusTransitionHistory


class InvalidStatusTransition(ValidationError):
    pass


# Un statut décrit un cycle métier propre à son modèle. Les transitions terminales
# ne sont pas réactivées implicitement: une réouverture doit devenir une action métier.
TRANSITIONS = {
    ("interactions", "contactrequest", "statut"): {
        "ENVOYE": {"MISSION_CONFIRME", "SANS_SUITE", "REFUSE"},
        "MISSION_CONFIRME": {"MISSION_TERMINEE"},
    },
    ("interactions", "demandecontact", "statut"): {
        "EN_ATTENTE": {"ACCEPTEE", "REFUSEE", "RETIREE"},
        "ACCEPTEE": {"RETIREE"},
    },
    ("missions", "missionapplication", "statut"): {
        "EN_ATTENTE": {"RETENU", "REFUSE", "MISSION_CLOTUREE"},
    },
    ("tickets", "ticket", "statut"): {
        "OUVERT": {"EN_COURS", "RESOLU"},
        "EN_COURS": {"OUVERT", "RESOLU"},
        "RESOLU": {"OUVERT"},
    },
    ("missions", "mission", "statut"): {
        "BROUILLON": {"ACTIVE", "ANNULEE"},
        "ACTIVE": {"TERMINEE", "ANNULEE"},
    },
    ("quality_control", "incidentreview", "statut"): {
        "OUVERT": {"ENQUETE", "ANALYSE", "CLOTURE"},
        "ENQUETE": {"ANALYSE", "CLOTURE"},
        "ANALYSE": {"ENQUETE", "CLOTURE"},
    },
    ("tresorerie", "transaction", "statut"): {
        "BROUILLON": {"VALIDEE", "ANNULEE"},
    },
    ("memberships", "membership", "statut"): {
        "EN_ATTENTE": {"VALIDE", "REFUSE"},
        "REFUSE": {"EN_ATTENTE"},
    },
    ("roster", "consultantprofile", "statut"): {
        "BROUILLON": {"SOUMIS", "REFUSE"},
        "SOUMIS": {"VALIDE", "REFUSE"},
        "VALIDE": {"SOUMIS"},
        "REFUSE": {"SOUMIS"},
    },
    ("roster", "consultantprofile", "eligibilite_decision"): {
        "NON_EVALUEE": {"ELIGIBLE_OPTION1", "SOUMIS_CONSEIL", "NON_ELIGIBLE"},
        "ELIGIBLE_OPTION1": {"NON_EVALUEE"},
        "SOUMIS_CONSEIL": {"ELIGIBLE_OPTION2", "NON_ELIGIBLE", "NON_EVALUEE"},
        "ELIGIBLE_OPTION2": {"NON_EVALUEE"},
        "NON_ELIGIBLE": {"NON_EVALUEE"},
    },
    ("web_public", "abonnenewsletter", "statut"): {
        "EN_ATTENTE": {"CONFIRME", "DESABONNE"},
        "CONFIRME": {"DESABONNE"},
        "DESABONNE": {"EN_ATTENTE", "CONFIRME"},
    },
    ("accounts", "user", "statut_qualite"): {
        "NORMAL": {"SURVEILLANCE", "SUSPENDU"},
        "SURVEILLANCE": {"SUSPENDU", "BANNI"},
        "SUSPENDU": {"NORMAL", "SURVEILLANCE", "BANNI"},
    },
    ("portals", "pourvoyeurprofile", "statut_onboarding"): {
        "EMAIL_A_CONFIRMER": {"VALIDE", "REFUSE", "SUSPENDU"},
        "AUTO": {"VALIDE", "SUSPENDU"},
        "EN_ATTENTE": {"VALIDE", "REFUSE", "SUSPENDU"},
        "VALIDE": {"SUSPENDU"},
        "SUSPENDU": {"VALIDE"},
    },
}


@transaction.atomic
def transition_status(instance, new_value, *, actor=None, reason="", field_name="statut"):
    """Valide, verrouille et journalise un changement d'état."""
    model = type(instance)
    key = (model._meta.app_label, model._meta.model_name, field_name)
    choices = dict(model._meta.get_field(field_name).flatchoices)
    if new_value not in choices:
        raise InvalidStatusTransition(f"État inconnu pour {model.__name__}: {new_value}.")

    locked = model._default_manager.select_for_update().get(pk=instance.pk)
    old_value = getattr(locked, field_name)
    if old_value == new_value:
        return locked
    allowed = TRANSITIONS.get(key, {}).get(old_value, set())
    if new_value not in allowed:
        raise InvalidStatusTransition(
            f"Transition interdite pour {model.__name__}: {old_value} → {new_value}."
        )
    setattr(locked, field_name, new_value)
    locked.save(update_fields=[field_name])
    StatusTransitionHistory.objects.create(
        content_type=ContentType.objects.get_for_model(model), object_id=locked.pk,
        field_name=field_name, previous_value=old_value, new_value=new_value,
        actor=actor, reason=reason[:255],
    )
    for field in model._meta.concrete_fields:
        setattr(instance, field.attname, getattr(locked, field.attname))
    return locked
