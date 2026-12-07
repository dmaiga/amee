"""Compatibilité des anciennes importations; les vues sont rangées par domaine."""

from portals.client_mission_views import (
    client_dashboard,
    ClientMissionCreateView,
    mission_close,
    ClientMissionListView,
    ClientMissionDetailView,
    detail_postulation_consultant,
    mission_add_document,
    application_update_status,
)
from portals.client_expert_views import (
    ExpertListView,
    ClientExpertDetailView,
    demander_mise_en_contact,
)
from portals.client_collaboration_views import (
    mises_en_contact,
    mise_en_contact_repondre,
    request_contact_client,
    client_collaborations,
    relancer_consultant,
    donner_feedback,
    client_feedback_list,
    client_feedback_detail,
    client_profile_settings,
)

__all__ = ['client_dashboard', 'ClientMissionCreateView', 'mission_close', 'ClientMissionListView', 'ClientMissionDetailView', 'detail_postulation_consultant', 'mission_add_document', 'application_update_status', 'ExpertListView', 'ClientExpertDetailView', 'demander_mise_en_contact', 'mises_en_contact', 'mise_en_contact_repondre', 'request_contact_client', 'client_collaborations', 'relancer_consultant', 'donner_feedback', 'client_feedback_list', 'client_feedback_detail', 'client_profile_settings']
