from django.urls import path
from django.views.generic import RedirectView
from portals.registration_views import plateforme_logout
from portals.client_mission_views import (
    ClientMissionCreateView, ClientMissionDetailView, ClientMissionListView,
    application_update_status, client_dashboard, detail_postulation_consultant,
    mission_add_document, mission_close,
)
from portals.network_views import (
    ReseauConsultantsView, bloques_client, bloques_membre, bloquer_utilisateur,
    debloquer_utilisateur, reseau_demander,
)
from portals.client_expert_views import ClientExpertDetailView, ExpertListView, demander_mise_en_contact
from portals.client_collaboration_views import (
    client_collaborations, client_feedback_detail, client_feedback_list,
    client_profile_settings, donner_feedback, mise_en_contact_repondre,
    mises_en_contact, relancer_consultant, request_contact_client,
)
from portals.member_dashboard_views import (
    ConsultantMissionDetailView, ConsultantMissionListView, edit_profile,
    membership_detail, member_profile, notification_redirect, portal_dashboard,
)
from portals.member_content_views import (
    article_detail, article_list, opportunity_detail, opportunities_list,
    resource_download, resources_list,
)
from portals.roster_views import (
    roster_accepter_reglement, roster_catalog_proposal, roster_dashboard,
    roster_disponibilite, roster_evaluations, roster_profile, roster_reexamen,
    roster_repetables,
)
from portals.consultant_views import mission_detail, sollicitation_detail, sollicitations_list, consultant_missions

urlpatterns = [
    # ==========================================
    # 1. AUTHENTIFICATION COMMUNE
    # ==========================================
  
    path("logout/", plateforme_logout, name="logout"),
    path(  "notifications/<int:notif_id>/", notification_redirect, name="notification_redirect"),
    # ==========================================
    # 2. ESPACE CLIENT (Institutions/Recruteurs)
    # ==========================================
    path("client/dashboard/", client_dashboard, name="client-dashboard"),
    
    # Roster & Experts (Vue Client)
    path("client/experts/", ExpertListView.as_view(), name="client_experts"),    
    path("client/experts/<int:consultant_id>/", ClientExpertDetailView.as_view(), name="client_expert_detail"),
    path("client/experts/<int:consultant_id>/contact/", demander_mise_en_contact, name="client_demander_contact"),
    
    # Gestion des Missions (Besoins)
    path("client/missions/", ClientMissionListView.as_view(), name="client_missions"),
    path("client/missions/create/", ClientMissionCreateView.as_view(), name="client_mission_create"),
    path("client/missions/<int:pk>/close/", mission_close, name="mission_close"),

    path("client/missions/detail/<int:pk>/", ClientMissionDetailView.as_view(), name="client_mission_detail"),
    path("client/missions/<int:mission_id>/add-document/", mission_add_document, name="mission_add_document"),
    path("applications/<int:pk>/detail/",detail_postulation_consultant, name="detail_postulation_consultant"),    
    path("applications/<int:pk>/<str:action>/",application_update_status,name="application_update_status"),
  
    # Interactions & Collaborations
    path("client/request-contact/", request_contact_client, name="request_contact_client"),    
    path("client/collaborations/", client_collaborations, name="client_collaborations"),
    path("client/relancer/<int:pk>/", relancer_consultant, name="relancer_consultant"),
    
    # Qualité (Feedback Client)
    path("client/feedbacks/", client_feedback_list, name="client_feedback_list"),
    path("client/feedback/<int:pk>/", client_feedback_detail, name="client_feedback_detail"),
    path("client/donner-feedback/<int:pk>/", donner_feedback, name="client_feedback"),
    path("client/feedback/<str:source>/<int:pk>/",donner_feedback, name="client_feedback"),
    
    
    # Paramètres
    path("client/profil/", client_profile_settings, name="client_profile_settings"),

    # ==========================================
    # 3. ESPACE MEMBRE & CONSULTANT (Adhérents)
    # ==========================================
    
    path("espace/", portal_dashboard, name="portal_dashboard"),
    
    
    path("espace/profile/", member_profile, name="member_profile"),
    path("espace/edit_profile/", edit_profile, name="edit_profile"),
    
    path("espace/missions/", ConsultantMissionListView.as_view(), name="consultant_mission_list"),
    path("espace/missions/<int:pk>/", ConsultantMissionDetailView.as_view(), name="consultant_mission_detail"),

    path("espace/roster/", roster_dashboard, name="roster_dashboard"),
    path("espace/roster/postuler/", roster_profile, name="roster_profile"),
    path("espace/roster/proposer-terme/", roster_catalog_proposal, name="roster_catalog_proposal"),
    path("espace/roster/donnees-repetables/", roster_repetables, name="roster_repetables"),
    
    path("espace/reseau/", ReseauConsultantsView.as_view(), name="reseau_consultants"),
    path("espace/reseau/<int:profil_id>/demander/", reseau_demander, name="reseau_demander"),
    path("espace/bloques/", bloques_membre, name="bloques_membre"),
    path("client/bloques/", bloques_client, name="bloques_client"),
    path("utilisateurs/<int:user_id>/bloquer/", bloquer_utilisateur, name="bloquer_utilisateur"),
    path("utilisateurs/<int:user_id>/debloquer/", debloquer_utilisateur, name="debloquer_utilisateur"),

    path("espace/mises-en-contact/", mises_en_contact, name="mises_en_contact"),
    path("espace/mises-en-contact/<int:pk>/repondre/", mise_en_contact_repondre, name="mise_en_contact_repondre"),

    path("espace/roster/reglement/accepter/", roster_accepter_reglement, name="roster_accepter_reglement"),
    path("espace/roster/evaluations/", roster_evaluations, name="roster_evaluations"),
    path("espace/roster/disponibilite/", roster_disponibilite, name="roster_disponibilite"),
    path("espace/roster/reexamen/", roster_reexamen, name="roster_reexamen"),

    path("espace/membership/",membership_detail, name="membership_detail",),

    path("espace/resources/",resources_list, name="resources_list",),
    path( "espace/resources/<int:pk>/download/",resource_download, name="resource_download"),
    
    path("espace/articles/", article_list, name="article_list"),
    path("espace/articke/", RedirectView.as_view(pattern_name="article_list", permanent=False)),
    path("espace/articles/<slug:slug>/",article_detail, name="article_detail"),
    
    path("espace/opportunites/",opportunities_list, name="opportunities_list",),
    path("espace/opportunites/<int:pk>/",opportunity_detail, name="opportunity_detail",),

    path("sollicitations/", sollicitations_list,name="sollicitations_list"),
    path("sollicitations/<int:pk>/",sollicitation_detail,name="consultant_sollicitation_detail" ),

    path("missions/",consultant_missions,name="consultant_missions"),
    path("missions/<int:pk>/", mission_detail, name="collaboration_mission_detail"),
]
