from django.urls import path

from tickets import views

urlpatterns = [
    path("", views.liste, name="ticket_liste"),
    path("nouveau/", views.nouveau, name="ticket_nouveau"),
    path("<int:pk>/", views.detail, name="ticket_detail"),
]
