from django.urls import path

from tickets import views

urlpatterns = [
    path("", views.liste, {"gestion": False}, name="ticket_liste"),
    path("nouveau/", views.nouveau, {"gestion": False}, name="ticket_nouveau"),
    path("<int:pk>/", views.detail, {"gestion": False}, name="ticket_detail"),
]
