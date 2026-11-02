"""Matrice des droits d'accès au backoffice, par rôle.

SUPERADMIN: tout. BUREAU: tout sauf la trésorerie. COMPTA: la trésorerie et la
consultation des membres. Le reste (clients, roster, missions, qualité, CMS,
gouvernance) est réservé au Bureau.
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
    "membres": {SUPERADMIN, BUREAU, COMPTA},
    "bureau": {SUPERADMIN, BUREAU},
}


def has_area_access(user, area):
    if not user.is_authenticated or not user.is_active:
        return False
    if not getattr(user, "is_active_account", True):
        return False
    if user.is_superuser:
        return True
    return user.role in AREAS[area]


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


def is_staff_user(user):
    """Bureau, comptabilité ou administrateur système."""
    return any(has_area_access(user, area) for area in ("tableau_de_bord",))
