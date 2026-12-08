def messagerie(request):
    """Nombre de messages non lus, pour le badge de la barre latérale (rafraîchi ensuite en AJAX)."""
    user = request.user
    if not user.is_authenticated or user.role not in ("CONSULTANT", "POURVOYEUR"):
        return {}
    from messagerie.services import nombre_non_lus

    return {"messagerie_non_lus": nombre_non_lus(user)}
