from django.urls import path

from messagerie import views

urlpatterns = [
    path("", views.liste, name="messagerie_liste"),
    path("avec/<int:user_id>/", views.fil, name="messagerie_fil"),
    path("api/etat/", views.api_etat, name="messagerie_api_etat"),
    path("api/avec/<int:user_id>/", views.api_nouveaux, name="messagerie_api_nouveaux"),
]
