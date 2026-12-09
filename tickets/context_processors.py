"""Pastille « Assistance » de l'utilisateur : réponses du Bureau qu'il n'a pas encore vues."""
from tickets import services


def assistance(request):
    user = request.user
    if not user.is_authenticated or not user.is_active or user.role not in services.ROLES_ASSISTANCE:
        return {}
    return {"assistance_non_lus": services.non_lus_utilisateur(user)}
