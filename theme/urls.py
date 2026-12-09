from django.urls import path

from theme import views

urlpatterns = [
    path("composants/", views.composants, name="theme_composants"),
]
