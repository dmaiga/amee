from django.urls import path
from django.views.generic import RedirectView
from django.shortcuts import redirect
from tickets import views as ticket_views
from . import groupe_gestion_views, messages_recus_views, newsletter_views, cms_views, referentiel_views, courrier_views, gallery_views, member_views, organization_views, treasury_views, web_views
from .web_views import demander_feedback, mission_detail, missions_list
from .quality_views import affecter_incident, feedback_detail, incident_detail, incidents_list, sanction_action, sanctions_list, statuer_incident


def _paiement_bureau_org_redirect(request, organisation_id):
    return redirect("bo_paiement_bureau")

urlpatterns = [
    # --- AUTHENTIFICATION & ACCÈS ---
    path("dashboard/", treasury_views.dashboard, name="bo_dashboard"),

    # --- TRÉSORERIE (Source de vérité financière) ---
    path("tresorerie/dashboard/",treasury_views.enrolement_dashboard,name="bo_enrolement_dashboard"),

    path("tresorerie/paiement-bureau/",treasury_views.paiement_bureau,name="bo_paiement_bureau"),
    path("backoffice/tresorerie/paiement-bureau/", RedirectView.as_view(pattern_name="bo_paiement_bureau", permanent=False)),

    path("tresorerie/paiement-bureau/<int:organisation_id>/", _paiement_bureau_org_redirect, name="bo_paiement_bureau_org"),
    path("backoffice/tresorerie/paiement-bureau/<int:organisation_id>/", RedirectView.as_view(pattern_name="bo_paiement_bureau_org", permanent=False)),

    path("tresorerie/paiement/", treasury_views.enroulement_paiement, name="bo_enregistrer_paiement"),
    path("tresorerie/paiement/cotisation", treasury_views.tresorerie_paiement_simple, name="bo_paiement_simple"),
    path("tresorerie/paiement/activation/<int:user_id>/", treasury_views.tresorerie_activation, name="bo_activation"),

    path("tresorerie/transactions/", treasury_views.transactions_list,name="bo_transactions"),
    path("tresorerie/audit/", treasury_views.audit_transactions, name="bo_tresorerie_audit"),
    path("tresorerie/transactions/<int:transaction_id>/", treasury_views.transaction_detail, name="bo_transaction_detail"),

    path("tresorerie/transactions/<int:transaction_id>/supprimer/", treasury_views.transaction_supprimer, name="bo_transaction_supprimer"),
    path("tresorerie/depense/", treasury_views.tresorerie_depense,name="bo_depense"),

    # --- ESPACE MEMBRES (Gestion administrative) ---
    path("membres/", member_views.membres_list, name="bo_membres"),
    path("membres/<int:user_id>/", member_views.membre_detail, name="bo_membre_detail"),
    path("membres/<int:user_id>/renvoyer-acces/", member_views.renvoyer_acces_membre, name="bo_renvoyer_acces_membre"),
    # -------- POURVOYEURS ----------
    path("pourvoyeurs/", member_views.pourvoyeurs_list, name="pourvoyeurs_list"),
    path("pourvoyeurs/<int:pk>/",member_views.pourvoyeur_detail, name="pourvoyeur_detail"),
    path("pourvoyeurs/<int:pk>/valider/",member_views.valider_pourvoyeur,name="valider_pourvoyeur"),
    path("pourvoyeurs/<int:pk>/renvoyer-acces/", member_views.renvoyer_acces_pourvoyeur, name="bo_renvoyer_acces_pourvoyeur"),
    path("pourvoyeurs/<int:pk>/refuser/",member_views.refuser_pourvoyeur,name="refuser_pourvoyeur"),
    path("pourvoyeurs/<int:pk>/suspendre/",member_views.suspendre_pourvoyeur,name="suspendre_pourvoyeur"),

    # --- ESPACE ROSTER (Validation des experts) ---
    path("roster/", member_views.roster_list, name="bo_roster"),
    path("roster/referentiels/", referentiel_views.referentiels, name="bo_referentiels"),
    path("roster/referentiels/autre/creer/", referentiel_views.referentiel_creer_depuis_autre, name="bo_referentiel_creer_autre"),
    path("roster/referentiels/<str:famille_code>/nouveau/", referentiel_views.referentiel_terme, name="bo_referentiel_nouveau"),
    path("roster/referentiels/<str:famille_code>/<int:terme_id>/", referentiel_views.referentiel_terme, name="bo_referentiel_modifier"),
    path("roster/<int:profil_id>/", member_views.roster_detail, name="bo_roster_detail"),
    path("roster/<int:profil_id>/decision/", member_views.roster_decision, name="bo_roster_decision"),
    path("roster/<int:profil_id>/demander-verification/", member_views.roster_demander_verification, name="bo_roster_demander_verification"),
    path("roster/<int:profil_id>/eligibilite/", member_views.roster_eligibilite, name="bo_roster_eligibilite"),
    path("roster/<int:profil_id>/recommander/", member_views.roster_recommander, name="bo_roster_recommander"),

    # --- GROUPE DE GESTION (SUPERADMIN) ---
    path("groupe-gestion/", groupe_gestion_views.groupe, name="bo_groupe_gestion"),
    path("groupe-gestion/ajouter/", groupe_gestion_views.ajouter, name="bo_groupe_gestion_ajouter"),
    path("groupe-gestion/lot/", groupe_gestion_views.modifier_plusieurs, name="bo_groupe_gestion_lot"),
    path("groupe-gestion/<int:acces_id>/", groupe_gestion_views.modifier, name="bo_groupe_gestion_modifier"),

    # --- MISSIONS & COLLABORATIONS ---
    path("missions/", missions_list, name="bo_missions"),
    path("demandes-contact/", web_views.demandes_contact_list, name="bo_demandes_contact"),
    path("signalements/", web_views.signalements_list, name="bo_signalements"),
    path("missions/<int:mission_id>/", mission_detail, name="bo_mission_detail"),
    path("contacts/<int:contact_id>/demander-feedback/",demander_feedback,name="bo_demander_feedback"),
    # ---  ---
    path("qualite/incidents/",incidents_list,name="bo_incidents"),
    path("qualite/incidents/<int:incident_id>/", incident_detail, name="bo_incident_detail"),
    path("qualite/sanctions/", sanctions_list, name="bo_sanctions"),
    path("qualite/sanctions/<int:sanction_id>/", sanction_action, name="bo_sanction_action"),
    path("qualite/feedback/<int:feedback_id>/",feedback_detail,name="bo_feedback_detail"),
    path("qualite/incidents/<int:incident_id>/affecter/", affecter_incident,name="bo_affecter_incident"),
    path( "qualite/incidents/<int:incident_id>/statuer/", statuer_incident,name="bo_statuer_incident"),
    # ---  ---

    # --- Assistance : tickets traités par la gestion (l'espace personnel a ses propres pages /tickets/) ---
    path("tickets/", ticket_views.liste, {"gestion": True}, name="bo_tickets_liste"),
    path("tickets/nouveau/", ticket_views.nouveau, {"gestion": True}, name="bo_ticket_nouveau"),
    path("tickets/<int:pk>/", ticket_views.detail, {"gestion": True}, name="bo_ticket_detail"),

    path("cms/", cms_views.cms_dashboard, name="bo_cms_dashboard"),

    path("cms/articles/", cms_views.articles_list, name="bo_articles_list"),
    path("cms/articles/create/", cms_views.article_form, name="bo_article_create"),
    path("cms/articles/<int:article_id>/", cms_views.article_detail, name="bo_article_detail"),
    path("cms/articles/<int:article_id>/edit/", cms_views.article_form, name="bo_article_edit"),
    path("cms/articles/<int:article_id>/supprimer/", cms_views.article_delete, name="bo_article_delete"),
    path("cms/articles/<int:article_id>/une/", cms_views.article_a_la_une, name="bo_article_une"),
    path("cms/articles/<int:article_id>/apercu/", cms_views.article_apercu, name="bo_article_apercu"),
    path("cms/corbeille/", cms_views.corbeille, name="bo_corbeille"),

    # ---  ---

    path("cms/ressources/", cms_views.ressources_list, name="bo_ressources_list"),
    path("cms/ressources/create/", cms_views.ressource_form, name="bo_ressource_create"),
    path("cms/ressources/<int:ressource_id>/", cms_views.ressource_detail, name="bo_ressource_detail"),
    path("cms/ressources/<int:ressource_id>/edit/", cms_views.ressource_form, name="bo_ressource_edit"),
    path("cms/ressources/<int:ressource_id>/supprimer/", cms_views.ressource_delete, name="bo_ressource_delete"),

    # ---  ---

    path("cms/opportunities/", cms_views.opportunities_list, name="bo_opportunities_list"),
    path("cms/opportunities/create/", cms_views.opportunity_form, name="bo_opportunity_create"),
    path("cms/opportunities/<int:opportunity_id>/", cms_views.opportunity_detail, name="bo_opportunity_detail"),
    path("cms/opportunities/<int:opportunity_id>/edit/", cms_views.opportunity_form, name="bo_opportunity_edit"),
    path("cms/opportunities/<int:opportunity_id>/supprimer/", cms_views.opportunity_delete, name="bo_opportunity_delete"),
    path("cms/opportunities/<int:opportunity_id>/apercu/", cms_views.opportunity_apercu, name="bo_opportunity_apercu"),

    # ---  ---

    path("cms/videos/", cms_views.videos_list, name="bo_videos_list"),
    path("cms/videos/create/", cms_views.video_form, name="bo_video_create"),
    path("cms/videos/<int:video_id>/edit/", cms_views.video_form, name="bo_video_edit"),
    path("cms/videos/<int:video_id>/supprimer/", cms_views.video_delete, name="bo_video_delete"),
    path("cms/videos/<int:video_id>/une/", cms_views.video_a_la_une, name="bo_video_une"),
    path("cms/videos/<int:video_id>/relancer/", cms_views.video_relancer, name="bo_video_relancer"),

    # ---  ---
    path('cms/galleries/', gallery_views.gallery_list, name='gallery_list'),
    path('cms/galleries/create/', gallery_views.gallery_create, name='gallery_create'),
    path('cms/galleries/<int:pk>/modifier/', gallery_views.gallery_update, name='gallery_update'),
    path('<int:pk>/modifier/', RedirectView.as_view(pattern_name='gallery_update', permanent=False)),
    path('cms/galleries/<int:pk>/', gallery_views.gallery_detail, name='gallery_detail'),
    path('cms/galleries/<int:pk>/une/', cms_views.gallery_a_la_une, name='bo_gallery_une'),
    path('cms/galleries/<int:pk>/delete/', gallery_views.gallery_delete, name='gallery_delete'),
    path('cms/galleries/photo/<int:pk>/supprimer/', gallery_views.gallery_photo_delete, name='photo_delete'),
    path('photo/<int:pk>/supprimer/', gallery_views.gallery_photo_delete),
    path('cms/galleries/video/<int:pk>/sortir/', gallery_views.gallery_video_detacher, name='video_detacher'),
    path('cms/galleries/video/<int:pk>/couverture/', gallery_views.gallery_video_couverture, name='video_couverture'),
    path('cms/galleries/video/<int:pk>/supprimer/', gallery_views.gallery_video_delete, name='video_delete'),
    path('cms/galleries/image/<int:pk>/delete/', gallery_views.gallery_image_delete, name='gallery_image_delete'),
    path("parametres/", organization_views.parametres_association, name="bo_parametres"),
    path("parametres/faq/", organization_views.questions_frequentes, name="bo_faq"),
    path("courrier/", courrier_views.courrier_file, name="bo_courrier"),
    path("courrier/<int:pk>/action/", courrier_views.courrier_action, name="bo_courrier_action"),
    path("messages-recus/", messages_recus_views.messages_recus, name="bo_messages_recus"),
    path("messages-recus/<int:pk>/", messages_recus_views.message_recu_detail, name="bo_message_recu_detail"),
    path("messages-recus/<int:pk>/action/", messages_recus_views.message_recu_action, name="bo_message_recu_action"),
    path("newsletter/", cms_views.newsletter_abonnes, name="bo_newsletter"),
    path("newsletter/export/", cms_views.newsletter_export, name="bo_newsletter_export"),
    path("newsletter/<int:pk>/", cms_views.newsletter_abonne_action, name="bo_newsletter_action"),
    path("newsletter/mise-en-avant/nouvelle/", newsletter_views.mise_en_avant_form, name="bo_mise_en_avant_create"),
    path("newsletter/mise-en-avant/<int:pk>/", newsletter_views.mise_en_avant_detail, name="bo_mise_en_avant_detail"),
    path("newsletter/mise-en-avant/<int:pk>/modifier/", newsletter_views.mise_en_avant_form, name="bo_mise_en_avant_edit"),
    path("newsletter/mise-en-avant/<int:pk>/action/", newsletter_views.mise_en_avant_action, name="bo_mise_en_avant_action"),

    # ---  ---

    path("mandats/", organization_views.mandat_list, name="mandat_list"),
    path("mandats/nouveau/", organization_views.mandat_form, name="mandat_create"),
    path("mandats/<int:pk>/modifier/", organization_views.mandat_form, name="mandat_edit"),

    path("mandats/<int:pk>/", organization_views.mandat_detail, name="mandat_detail"),
    path("mandats/<int:pk>/approuver-mot/", organization_views.mandat_approuver_mot, name="mandat_approuver_mot"),
    path("mandats/<int:mandat_id>/add-member/", organization_views.boardmembership_add, name="boardmembership_add"),
    path("affectations/<int:pk>/edit/", organization_views.boardmembership_update, name="boardmembership_update"),
    path("affectations/<int:pk>/delete/", organization_views.boardmembership_delete, name="boardmembership_delete"),
    path("mandats/<int:pk>/toggle/", organization_views.mandat_toggle, name="mandat_toggle"),

    path("fonctions/", organization_views.boardrole_list, name="boardrole_list"),
    path("fonctions/create/", organization_views.boardrole_create, name="boardrole_create"),
    path("fonctions/<int:pk>/edit/", organization_views.boardrole_update, name="boardrole_update"),
    path("fonctions/<int:pk>/toggle/", organization_views.boardrole_toggle, name="boardrole_toggle"),

    # ---  ---

    path("organisations/", organization_views.organisations_list, name="bo_organisations_list"),
    path("organisations/create/", organization_views.organisation_form, name="bo_organisation_create"),
    path("organisations/<int:organisation_id>/", organization_views.organisation_detail, name="bo_organisation_detail"),
    path("organisations/<int:organisation_id>/basculer-actif/", organization_views.organisation_basculer_actif, name="bo_organisation_basculer"),
    path("organisations/<int:organisation_id>/edit/", organization_views.organisation_form, name="bo_organisation_edit"),

]
