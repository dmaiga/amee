"""
URL configuration for amee project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.templatetags.static import static as static_url
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.contrib.auth import views as auth_views
from django.urls import include, path
from web_public import views as web_views
from django.views.generic import RedirectView

from amee.private_files import private_file
from portals.forms import CustomSetPasswordForm
from portals.registration_views import (
    adhesion_dossier,
    confirmer_inscription,
    plateforme_login,
    register_view,
    renvoyer_confirmation,
)
from portals.member_dashboard_views import ReinitialisationLimitee
from web_public.sitemaps import PublicSitemap, ArticleSitemap, GallerySitemap
from web_public.views import robots_txt

sitemaps = {"pages": PublicSitemap, "articles": ArticleSitemap, "galeries": GallerySitemap}

handler400 = 'web_public.error_views.bad_request'
handler403 = 'web_public.error_views.permission_denied'
handler404 = 'web_public.error_views.page_not_found'
handler500 = 'web_public.error_views.server_error'

urlpatterns = [
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),
    path('favicon.ico', RedirectView.as_view(url=static_url('web_public/img/favicon.ico'), permanent=True)),
    path('admin/', admin.site.urls),
    path('fichiers/<path:name>', private_file, name='private_file'),
    path('', web_views.acceuil, name='acceuil'),  # l'accueil du site public est la page par défaut
    path('web/', RedirectView.as_view(url='/', permanent=True, query_string=True)),  # ancienne adresse de l'accueil
    path('login/', plateforme_login, name='login'),
    path('inscription/', register_view, name='inscription'),
    path('inscription/confirmer/<str:token>/', confirmer_inscription, name='confirmer_inscription'),
    path('inscription/renvoyer/', renvoyer_confirmation, name='renvoyer_confirmation'),
    path('candidature/', adhesion_dossier, name='adhesion_dossier'),

    # Password reset
    path("password-reset/", ReinitialisationLimitee.as_view(template_name="auth/password_reset_form.html"), name="password_reset"),
    path("password-reset/done/", auth_views.PasswordResetDoneView.as_view(template_name="auth/password_reset_done.html"), name="password_reset_done"),
    path("reset/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(form_class=CustomSetPasswordForm, template_name="auth/password_reset_confirm.html"), name="password_reset_confirm"),
    path("reset/done/", auth_views.PasswordResetCompleteView.as_view(template_name="auth/password_reset_complete.html"), name="password_reset_complete"),

    path("portals/", include("portals.urls")),
    path("tickets/", include("tickets.urls")),
    path("messagerie/", include("messagerie.urls")),
    path("signalements/", include("quality_control.urls")),
    path("web/", include("web_public.urls")),
    path("backoffice/", include("backoffice.urls")),
    path("_interface/", include("theme.urls")),  # revue des composants, 404 hors DEBUG
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )

if settings.DEBUG:
    # Aperçu des pages d'erreur en développement (en DEBUG, Django affiche sa page technique).
    from web_public import error_views

    urlpatterns += [
        path('_erreurs/400/', lambda r: error_views.bad_request(r)),
        path('_erreurs/403/', lambda r: error_views.permission_denied(r)),
        path('_erreurs/403-csrf/', lambda r: error_views.csrf_failure(r)),
        path('_erreurs/404/', lambda r: error_views.page_not_found(r)),
        path('_erreurs/500/', lambda r: error_views.server_error(r)),
    ]
