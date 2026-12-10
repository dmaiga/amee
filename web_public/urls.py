from django.urls import path
from . import views

urlpatterns = [
    path('galeries/', views.gallery_list, name='public_gallery_list'),
    path('galeries/<slug:slug>/', views.gallery_detail, name='public_gallery_detail'),
    path('association/presentation/', views.about_association, name='about_association'),
    path('association/bureau/', views.board_list, name='board_list'),
    path('bureau/<int:pk>', views.organization_detail, name='organization_detail'),

    path('publications/', views.publications, name='publications'),
    path('publications/articles/<slug:slug>/', views.article_detail, name='pub_article_detail'),
    path('publications/ressources/<int:pk>/', views.ressource_detail, name='pub_ressource_detail'),
    path('publications/ressources/<int:pk>/telecharger/', views.ressource_telecharger, name='pub_ressource_telecharger'),
    path('publications/opportunite/<int:pk>/', views.opportunity_detail, name='pub_opportunity_detail'),
    
    path('roster/', views.roster_retire),
    path('roster/reglement/', views.reglement_roster, name='reglement_roster'),
    path('roster/<int:pk>/', views.roster_detail_retire),

    path('newsletter/abonner/', views.newsletter_abonner, name='newsletter_abonner'),
    path('newsletter/confirmer/<str:jeton>/', views.newsletter_confirmer, name='newsletter_confirmer'),
    path('newsletter/desinscription/<str:jeton>/', views.newsletter_desabonner, name='newsletter_desabonner'),

    path('adhesion-info/', views.adhesion_info_view, name='adhesion_info'),
    path('contact/', views.contact_view, name='contact'),
    path('politique-de-confidentialite/', views.politique_confidentialite, name='politique_confidentialite'),
    path('cgu/', views.conditions_utilisation, name='conditions_utilisation'),
]
