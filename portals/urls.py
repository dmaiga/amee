from django.urls import path, re_path
from django.views.generic import RedirectView
from portals.registration_views import plateforme_logout
from portals.pourvoyeur_navigation_views import invitations, missions_confirmees, mises_en_relation_pourvoyeur, ancien_suivi
from portals.pourvoyeur_mission_views import (
    PourvoyeurMissionCreateView, PourvoyeurMissionDetailView, PourvoyeurMissionListView,
    application_update_status, pourvoyeur_dashboard, detail_postulation_consultant,
    mission_add_document, mission_close, mission_partager, mission_retirer_partage,
)
from portals.network_views import (
    ReseauConsultantsView, bloques_pourvoyeur, bloques_membre, bloquer_utilisateur,
    debloquer_utilisateur, reseau_demander,
)
from portals.pourvoyeur_expert_views import PourvoyeurExpertDetailView, ExpertListView, demander_mise_en_contact
from portals.pourvoyeur_collaboration_views import (
    pourvoyeur_feedback_detail, pourvoyeur_feedback_list,
    pourvoyeur_profile_settings, donner_feedback, mise_en_contact_repondre,
    mises_en_contact, relancer_consultant, request_contact_pourvoyeur,
)
from portals.member_dashboard_views import (
    ConsultantMissionDetailView, ConsultantMissionListView, edit_profile,
    membership_detail, member_profile, notification_redirect, portal_dashboard, profil_visibilite,
)
from portals.member_content_views import (
    article_detail, article_list, opportunity_detail, opportunities_list,
    resource_detail, resource_download, resources_list,
)
from portals.roster_views import (
    roster_accepter_reglement, roster_catalog_proposal, roster_cv, roster_dashboard,
    roster_disponibilite, roster_evaluations, roster_profile, roster_reexamen,
    roster_repetables,
)
from portals.consultant_views import mission_detail, sollicitation_detail, sollicitations_list, consultant_missions

urlpatterns = [
    # Anciennes adresses de l'espace pourvoyeur (liens d'e-mails, notifications et favoris déjà émis).
    re_path(r"^client/(?P<reste>.*)$", RedirectView.as_view(url="/portals/pourvoyeur/%(reste)s", permanent=True, query_string=True)),
    # ==========================================
    # 1. AUTHENTIFICATION COMMUNE
    # ==========================================
  
    path("logout/", plateforme_logout, name="logout"),
    path(  "notifications/<int:notif_id>/", notification_redirect, name="notification_redirect"),
    # ==========================================
    # 2. ESPACE POURVOYEUR (Institutions/Recruteurs)
    # ==========================================
    path("pourvoyeur/dashboard/", pourvoyeur_dashboard, name="pourvoyeur-dashboard"),
    path("pourvoyeur/invitations/", invitations, name="pourvoyeur_invitations"),
    path("pourvoyeur/missions-confirmees/", missions_confirmees, name="pourvoyeur_missions_confirmees"),
    path("pourvoyeur/mises-en-relation/", mises_en_relation_pourvoyeur, name="pourvoyeur_mises_en_relation"),
    
    # Roster & Experts (vue pourvoyeur)
    path("pourvoyeur/experts/", ExpertListView.as_view(), name="pourvoyeur_experts"),    
    path("pourvoyeur/experts/<int:consultant_id>/", PourvoyeurExpertDetailView.as_view(), name="pourvoyeur_expert_detail"),
    path("pourvoyeur/experts/<int:consultant_id>/contact/", demander_mise_en_contact, name="pourvoyeur_demander_contact"),
    
    # Gestion des Missions (Besoins)
    path("pourvoyeur/missions/", PourvoyeurMissionListView.as_view(), name="pourvoyeur_missions"),
    path("pourvoyeur/missions/create/", PourvoyeurMissionCreateView.as_view(), name="pourvoyeur_mission_create"),
    path("pourvoyeur/missions/<int:pk>/close/", mission_close, name="mission_close"),
    path("pourvoyeur/missions/<int:pk>/partager/", mission_partager, name="mission_partager"),
    path("pourvoyeur/missions/<int:pk>/partage/<int:consultant_id>/retirer/", mission_retirer_partage, name="mission_retirer_partage"),

    path("pourvoyeur/missions/detail/<int:pk>/", PourvoyeurMissionDetailView.as_view(), name="pourvoyeur_mission_detail"),
    path("pourvoyeur/missions/<int:mission_id>/add-document/", mission_add_document, name="mission_add_document"),
    path("applications/<int:pk>/detail/",detail_postulation_consultant, name="detail_postulation_consultant"),    
    path("applications/<int:pk>/<str:action>/",application_update_status,name="application_update_status"),
  
    # Interactions & Collaborations
    path("pourvoyeur/request-contact/", request_contact_pourvoyeur, name="request_contact_pourvoyeur"),    
    path("pourvoyeur/collaborations/", ancien_suivi, name="pourvoyeur_collaborations"),
    path("pourvoyeur/relancer/<int:pk>/", relancer_consultant, name="relancer_consultant"),
    
    # Qualité (feedback pourvoyeur)
    path("pourvoyeur/feedbacks/", pourvoyeur_feedback_list, name="pourvoyeur_feedback_list"),
    path("pourvoyeur/feedback/<int:pk>/", pourvoyeur_feedback_detail, name="pourvoyeur_feedback_detail"),
    path("pourvoyeur/donner-feedback/<int:pk>/", donner_feedback, name="pourvoyeur_feedback"),
    path("pourvoyeur/feedback/<str:source>/<int:pk>/",donner_feedback, name="pourvoyeur_feedback"),
    
    
    # Paramètres
    path("pourvoyeur/profil/", pourvoyeur_profile_settings, name="pourvoyeur_profile_settings"),

    # ==========================================
    # 3. ESPACE MEMBRE & CONSULTANT (Adhérents)
    # ==========================================
    
    path("espace/", portal_dashboard, name="portal_dashboard"),
    path("espace/visibilite/", profil_visibilite, name="profil_visibilite"),
    
    
    path("espace/profile/", member_profile, name="member_profile"),
    path("espace/edit_profile/", edit_profile, name="edit_profile"),
    
    path("espace/missions/", ConsultantMissionListView.as_view(), name="consultant_mission_list"),
    path("espace/missions/<int:pk>/", ConsultantMissionDetailView.as_view(), name="consultant_mission_detail"),

    path("espace/roster/", roster_dashboard, name="roster_dashboard"),
    path("espace/roster/postuler/", roster_profile, name="roster_profile"),
    path("espace/roster/proposer-terme/", roster_catalog_proposal, name="roster_catalog_proposal"),
    path("espace/roster/donnees-repetables/", roster_repetables, name="roster_repetables"),
    path("espace/roster/cv/", roster_cv, name="roster_cv"),
    
    path("espace/reseau/", ReseauConsultantsView.as_view(), name="reseau_consultants"),
    path("espace/reseau/<int:profil_id>/demander/", reseau_demander, name="reseau_demander"),
    path("espace/bloques/", bloques_membre, name="bloques_membre"),
    path("pourvoyeur/bloques/", bloques_pourvoyeur, name="bloques_pourvoyeur"),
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
    path("espace/resources/<int:pk>/", resource_detail, name="resource_detail"),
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
