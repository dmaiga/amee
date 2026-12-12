"""Visibilité d'une personne dans le réseau et consentements (lot 22).

Règle : visible par défaut, profil privé au choix de la personne. Un profil privé est absent de l'annuaire, du roster,
des recherches et des invitations ; seules les personnes de son registre (contacts acceptés, conversations déjà
ouvertes) peuvent lui écrire. Les coordonnées ne sortent jamais sans mise en relation acceptée.
"""
from django.utils import timezone

from accounts.models import Consentement

VERSION_REGLE_RESEAU = "2026-12"


def enregistrer_consentement(user, type_, version=""):
    return Consentement.objects.create(user=user, type=type_, version=version)


def accepter_regle_reseau(user):
    """Horodate l'acceptation de la règle du réseau (à l'inscription)."""
    maintenant = timezone.now()
    user.consentement_reseau_le = maintenant
    Consentement.objects.create(user=user, type=Consentement.RESEAU, version=VERSION_REGLE_RESEAU, accepte_le=maintenant)


def definir_visibilite(user, visible):
    """Rend le profil visible (True) ou privé (False). Réversible, sans pénalité."""
    user.profil_prive = not visible
    user.save(update_fields=["profil_prive"])


def dernier_consentement(user, type_):
    """Dernier consentement de ce type, ou None."""
    return Consentement.objects.filter(user=user, type=type_).order_by("-accepte_le", "-pk").first()
