"""Compatibilité des anciennes importations; les vues sont rangées par domaine."""

from portals.pourvoyeur_mission_views import (
    pourvoyeur_dashboard,
    PourvoyeurMissionCreateView,
    mission_close,
    PourvoyeurMissionListView,
    PourvoyeurMissionDetailView,
    detail_postulation_consultant,
    mission_add_document,
    application_update_status,
)
from portals.pourvoyeur_expert_views import (
    ExpertListView,
    PourvoyeurExpertDetailView,
    demander_mise_en_contact,
)
from portals.pourvoyeur_collaboration_views import (
    mises_en_contact,
    mise_en_contact_repondre,
    request_contact_pourvoyeur,
    pourvoyeur_collaborations,
    relancer_consultant,
    donner_feedback,
    pourvoyeur_feedback_list,
    pourvoyeur_feedback_detail,
    pourvoyeur_profile_settings,
)

__all__ = ['pourvoyeur_dashboard', 'PourvoyeurMissionCreateView', 'mission_close', 'PourvoyeurMissionListView', 'PourvoyeurMissionDetailView', 'detail_postulation_consultant', 'mission_add_document', 'application_update_status', 'ExpertListView', 'PourvoyeurExpertDetailView', 'demander_mise_en_contact', 'mises_en_contact', 'mise_en_contact_repondre', 'request_contact_pourvoyeur', 'pourvoyeur_collaborations', 'relancer_consultant', 'donner_feedback', 'pourvoyeur_feedback_list', 'pourvoyeur_feedback_detail', 'pourvoyeur_profile_settings']
