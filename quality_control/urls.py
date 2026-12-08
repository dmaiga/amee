from django.urls import path

from quality_control import views

urlpatterns = [
    path("", views.liste, name="signalement_liste"),
    path("nouveau/<int:contact_id>/", views.nouveau, name="signalement_nouveau"),
]
