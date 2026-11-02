def can_manage_roster(user):
    """Admission consultant: Bureau et administrateur système."""

    if not user.is_authenticated:
        return False

    return user.is_superuser or user.role in ["BUREAU", "SUPERADMIN"]
