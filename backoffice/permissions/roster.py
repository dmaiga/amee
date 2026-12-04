from amee.access import has_area_access


def can_manage_roster(user):
    """Admission consultant: personnes habilitées au backoffice."""
    return has_area_access(user, "bureau")
