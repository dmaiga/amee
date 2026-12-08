"""Matrice des droits d'accès au backoffice, par rôle.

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


def has_area_access(user, area):
    if not user.is_authenticated or not user.is_active:
        return False
    if not getattr(user, "is_active_account", True):
        return False
    if user.is_superuser:
        return True
    if user.role in AREAS[area]:
        return True
    # Un membre consultant peut aussi siéger au Bureau. Son mandat courant,
    # avec une adhésion encore active, ouvre les écrans Bureau sans changer son rôle.
    if area in {"tableau_de_bord", "bureau", "membres", "parametres"}:
        return bool(getattr(user, "est_membre_bureau_actif", False))
    return False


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
        if not request.user.is_active or not getattr(request.user, "is_active_account", True):
            raise PermissionDenied
        if not (request.user.is_superuser or request.user.role == SUPERADMIN):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return wrapper


def is_staff_user(user):
    """Bureau, comptabilité ou administrateur système."""
    return any(has_area_access(user, area) for area in ("tableau_de_bord",))
