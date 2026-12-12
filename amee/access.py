"""Matrice des droits d'accès au backoffice, par rôle de gestion (groupe de gestion, lot 21).

SUPERADMIN: tout. BUREAU: tout sauf la trésorerie (paramètres du site et file d'e-mails compris). COMPTA: tous les espaces,
y compris la trésorerie dont il a la responsabilité.
"""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied

BUREAU = "BUREAU"
COMPTA = "COMPTA"
SUPERADMIN = "SUPERADMIN"

# Espaces du backoffice -> rôles autorisés.
AREAS = {
    "tableau_de_bord": {SUPERADMIN, BUREAU, COMPTA},
    "tresorerie": {SUPERADMIN, COMPTA},
    # Paramètres du site et file d'e-mails: le Bureau les règle lui-même, sans passer par le SUPERADMIN.
    "parametres": {SUPERADMIN, BUREAU},
    "membres": {SUPERADMIN, BUREAU, COMPTA},
    "bureau": {SUPERADMIN, BUREAU, COMPTA},
}


def role_gestion(user):
    """Rôle de gestion de la personne (SUPERADMIN, BUREAU, COMPTA) ou None.

    L'accès vient du groupe de gestion (`accounts.AccesGestion`), pas de `User.role` ni du mandat du Bureau :
    un consultant du groupe garde son identité. Un superutilisateur système est SUPERADMIN.
    """
    if not user.is_authenticated or not user.is_active:
        return None
    if not getattr(user, "is_active_account", True):
        return None
    if user.is_superuser:
        return SUPERADMIN
    from accounts.models import AccesGestion
    return AccesGestion.objects.filter(user=user, actif=True).values_list("role", flat=True).first()


def has_area_access(user, area):
    return role_gestion(user) in AREAS[area]


def area_required(area):
    """Anonyme: redirigé vers la connexion. Connecté sans le bon rôle: 403."""

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not has_area_access(request.user, area):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


def superadmin_required(view):
    """Limite une vue aux comptes du rôle SUPERADMIN (et superusers système)."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect_to_login(request.get_full_path())
        if role_gestion(request.user) != SUPERADMIN:
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def is_staff_user(user):
    """Bureau, comptabilité ou administrateur système."""
    return any(has_area_access(user, area) for area in ("tableau_de_bord",))
