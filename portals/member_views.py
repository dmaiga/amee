"""Compatibilité des anciennes importations; les vues sont rangées par domaine."""

from portals.member_dashboard_views import (
    portal_dashboard,
    ConsultantMissionListView,
    ConsultantMissionDetailView,
    member_profile,
    edit_profile,
    membership_detail,
    notification_redirect,
    ReinitialisationLimitee,
)
from portals.roster_views import (
    roster_dashboard,
    roster_accepter_reglement,
    roster_evaluations,
    roster_disponibilite,
    roster_reexamen,
    roster_profile,
    roster_catalog_proposal,
    roster_repetables,
)
from portals.member_content_views import (
    resources_list,
    resource_download,
    article_list,
    article_detail,
    opportunities_list,
    opportunity_detail,
)
from portals.consultant_views import (
    sollicitations_list,
    sollicitation_detail,
    consultant_missions,
    mission_detail,
)

__all__ = ['portal_dashboard', 'ConsultantMissionListView', 'ConsultantMissionDetailView', 'member_profile', 'edit_profile', 'membership_detail', 'notification_redirect', 'ReinitialisationLimitee', 'roster_dashboard', 'roster_accepter_reglement', 'roster_evaluations', 'roster_disponibilite', 'roster_reexamen', 'roster_profile', 'roster_catalog_proposal', 'roster_repetables', 'resources_list', 'resource_download', 'article_list', 'article_detail', 'opportunities_list', 'opportunity_detail', 'sollicitations_list', 'sollicitation_detail', 'consultant_missions', 'mission_detail']
