from django.urls import path, include
from .web_views import *
from backoffice import views, web_views
from django.views.generic import RedirectView

urlpatterns = [
    # --- AUTHENTIFICATION & ACCÈS ---
    path("dashboard/", dashboard, name="bo_dashboard"),

    # --- TRÉSORERIE (Source de vérité financière) ---
    path("tresorerie/dashboard/",web_views.enrolement_dashboard,name="bo_enrolement_dashboard"),
    
    path("tresorerie/paiement-bureau/",web_views.paiement_bureau,name="bo_paiement_bureau"),
    path("backoffice/tresorerie/paiement-bureau/", RedirectView.as_view(pattern_name="bo_paiement_bureau", permanent=False)),

    path("tresorerie/paiement-bureau/<int:organisation_id>/",web_views.paiement_bureau, name="bo_paiement_bureau_org"),
    path("backoffice/tresorerie/paiement-bureau/<int:organisation_id>/", RedirectView.as_view(pattern_name="bo_paiement_bureau_org", permanent=False)),

    path("tresorerie/paiement/", enroulement_paiement, name="bo_enregistrer_paiement"),
    path("tresorerie/paiement/cotisation", tresorerie_paiement_simple, name="bo_paiement_simple"),
    path("tresorerie/paiement/activation/<int:user_id>/", tresorerie_activation, name="bo_activation"),
    
    path("tresorerie/transactions/",transactions_list,name="bo_transactions"),
    path("tresorerie/audit/", web_views.audit_transactions, name="bo_tresorerie_audit"),
    path("tresorerie/transactions/<int:transaction_id>/", transaction_detail, name="bo_transaction_detail"),

    path("tresorerie/transactions/<int:transaction_id>/supprimer/", transaction_supprimer, name="bo_transaction_supprimer"),
    path("tresorerie/depense/",tresorerie_depense,name="bo_depense"),
    
    # --- ESPACE MEMBRES (Gestion administrative) ---
    path("membres/", membres_list, name="bo_membres"),
    path("membres/<int:user_id>/", membre_detail, name="bo_membre_detail"),
    path("membres/<int:user_id>/renvoyer-acces/", web_views.renvoyer_acces_membre, name="bo_renvoyer_acces_membre"),
    # -------- CLIENTS ----------
    path("clients/", web_views.clients_list, name="clients_list"),
    path("clients/<int:pk>/",web_views.client_detail, name="client_detail"),
    path("clients/<int:pk>/valider/",web_views.valider_client,name="valider_client"),
    path("clients/<int:pk>/renvoyer-acces/", web_views.renvoyer_acces_client, name="bo_renvoyer_acces_client"),
    path("clients/<int:pk>/refuser/",web_views.refuser_client,name="refuser_client"),
    path("clients/<int:pk>/suspendre/",web_views.suspendre_client,name="suspendre_client"),

    # --- ESPACE ROSTER (Validation des experts) ---
    path("roster/", roster_list, name="bo_roster"),
    path("roster/<int:profil_id>/", roster_detail, name="bo_roster_detail"),
    path("roster/<int:profil_id>/decision/", roster_decision, name="bo_roster_decision"),
    path("roster/<int:profil_id>/demander-verification/", roster_demander_verification, name="bo_roster_demander_verification"),
    path("roster/<int:profil_id>/eligibilite/", roster_eligibilite, name="bo_roster_eligibilite"),
    path("roster/<int:profil_id>/recommander/", roster_recommander, name="bo_roster_recommander"),

    # --- MISSIONS & COLLABORATIONS ---
    path("missions/", missions_list, name="bo_missions"),
    path("demandes-contact/", web_views.demandes_contact_list, name="bo_demandes_contact"),
    path("missions/<int:mission_id>/", mission_detail, name="bo_mission_detail"),
    path("contacts/<int:contact_id>/demander-feedback/",demander_feedback,name="bo_demander_feedback"),
    # ---  ---
    path("qualite/incidents/",incidents_list,name="bo_incidents"),
    path("qualite/sanctions/", sanctions_list, name="bo_sanctions"),
    path("qualite/sanctions/<int:signalement_id>/", sanction_action, name="bo_sanction_action"),
    path("qualite/feedback/<int:feedback_id>/",feedback_detail,name="bo_feedback_detail"),
    path("qualite/incidents/<int:incident_id>/affecter/", affecter_incident,name="bo_affecter_incident"),
    path( "qualite/incidents/<int:incident_id>/statuer/", statuer_incident,name="bo_statuer_incident"),
    # ---  ---

    path("cms/", web_views.cms_dashboard, name="bo_cms_dashboard"),

    path("cms/articles/", web_views.articles_list, name="bo_articles_list"),
    path("cms/articles/create/", web_views.article_form, name="bo_article_create"),
    path("cms/articles/<int:article_id>/", web_views.article_detail, name="bo_article_detail"),
    path("cms/articles/<int:article_id>/edit/", web_views.article_form, name="bo_article_edit"),

    # ---  ---

    path("cms/ressources/", web_views.ressources_list, name="bo_ressources_list"),
    path("cms/ressources/create/", web_views.ressource_form, name="bo_ressource_create"),
    path("cms/ressources/<int:ressource_id>/", web_views.ressource_detail, name="bo_ressource_detail"),
    path("cms/ressources/<int:ressource_id>/edit/", web_views.ressource_form, name="bo_ressource_edit"),

    # ---  ---

    path("cms/opportunities/", web_views.opportunities_list, name="bo_opportunities_list"),
    path("cms/opportunities/create/", web_views.opportunity_form, name="bo_opportunity_create"),
    path("cms/opportunities/<int:opportunity_id>/", web_views.opportunity_detail, name="bo_opportunity_detail"),
    path("cms/opportunities/<int:opportunity_id>/edit/", web_views.opportunity_form, name="bo_opportunity_edit"),

    # ---  ---
    path('cms/galleries/', web_views.gallery_list, name='gallery_list'),
    path('cms/galleries/create/', web_views.gallery_create, name='gallery_create'),
    path('cms/galleries/<int:pk>/modifier/', web_views.gallery_update, name='gallery_update'),
    path('<int:pk>/modifier/', RedirectView.as_view(pattern_name='gallery_update', permanent=False)),
    path('cms/galleries/<int:pk>/', web_views.gallery_detail, name='gallery_detail'),
    path('cms/galleries/<int:pk>/delete/', web_views.gallery_delete, name='gallery_delete'),
    path('cms/galleries/photo/<int:pk>/supprimer/', web_views.gallery_photo_delete, name='photo_delete'),
    path('photo/<int:pk>/supprimer/', web_views.gallery_photo_delete),
    path('cms/galleries/image/<int:pk>/delete/', web_views.gallery_image_delete, name='gallery_image_delete'),
    path("parametres/", web_views.parametres_association, name="bo_parametres"),
    path("newsletter/", web_views.newsletter_abonnes, name="bo_newsletter"),
    path("newsletter/export/", web_views.newsletter_export, name="bo_newsletter_export"),
    path("newsletter/<int:pk>/", web_views.newsletter_abonne_action, name="bo_newsletter_action"),

    # ---  ---

    path("mandats/", web_views.mandat_list, name="mandat_list"),
    path("mandats/nouveau/", web_views.mandat_form, name="mandat_create"),
    path("mandats/<int:pk>/modifier/", web_views.mandat_form, name="mandat_edit"),
    
    path("mandats/<int:pk>/", web_views.mandat_detail, name="mandat_detail"),
    path("mandats/<int:pk>/approuver-mot/", web_views.mandat_approuver_mot, name="mandat_approuver_mot"),
    path("mandats/<int:mandat_id>/add-member/", web_views.boardmembership_add, name="boardmembership_add"),
    path("affectations/<int:pk>/edit/", web_views.boardmembership_update, name="boardmembership_update"),
    path("affectations/<int:pk>/delete/", web_views.boardmembership_delete, name="boardmembership_delete"),
    path("mandats/<int:pk>/toggle/", web_views.mandat_toggle, name="mandat_toggle"),
    
    path("fonctions/", web_views.boardrole_list, name="boardrole_list"),
    path("fonctions/create/", web_views.boardrole_create, name="boardrole_create"),
    path("fonctions/<int:pk>/edit/", web_views.boardrole_update, name="boardrole_update"),
    path("fonctions/<int:pk>/toggle/", web_views.boardrole_toggle, name="boardrole_toggle"), 
    
    # ---  ---
    
    path("organisations/", web_views.organisations_list, name="bo_organisations_list"),
    path("organisations/create/", web_views.organisation_form, name="bo_organisation_create"),
    path("organisations/<int:organisation_id>/", web_views.organisation_detail, name="bo_organisation_detail"),
    path("organisations/<int:organisation_id>/edit/", web_views.organisation_form, name="bo_organisation_edit"),

]
