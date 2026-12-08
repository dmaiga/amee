"""Envoie un e-mail de test avec la configuration SMTP réelle et affiche le résultat (sans jamais afficher le mot de passe).

Usage: python manage.py tester_email adresse@exemple.org
Envoi immédiat, hors file d'attente: sert à valider EMAIL_HOST, EMAIL_PORT, EMAIL_USE_SSL/TLS, l'identifiant
et l'adresse d'expédition avant d'ouvrir le site.
"""
from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Envoie un e-mail de test avec la configuration SMTP réelle."

    def add_arguments(self, parser):
        parser.add_argument("adresse", help="Adresse qui reçoit le message de test.")

    def handle(self, *args, adresse, **options):
        self.stdout.write(
            f"Backend: {settings.EMAIL_BACKEND}\n"
            f"Serveur: {settings.EMAIL_HOST or '(vide)'}:{settings.EMAIL_PORT} "
            f"SSL={settings.EMAIL_USE_SSL} TLS={settings.EMAIL_USE_TLS}\n"
            f"Identifiant: {settings.EMAIL_HOST_USER or '(vide)'} ; mot de passe: "
            f"{'renseigné' if settings.EMAIL_HOST_PASSWORD else 'VIDE'}\n"
            f"Expéditeur: {settings.DEFAULT_FROM_EMAIL}\n"
            f"SITE_URL: {settings.SITE_URL}"
        )
        if "console" in settings.EMAIL_BACKEND or "locmem" in settings.EMAIL_BACKEND:
            self.stdout.write(self.style.WARNING("Backend console/test: le message s'affiche ci-dessous, il ne part pas."))
        try:
            send_mail(
                "Test d'envoi - AMEE",
                f"Ce message confirme que le serveur d'envoi de la plateforme AMEE fonctionne.\n\nSite : {settings.SITE_URL}",
                None, [adresse], fail_silently=False,
            )
        except Exception as erreur:
            raise CommandError(f"Échec d'envoi: {type(erreur).__name__}: {erreur}") from erreur
        self.stdout.write(self.style.SUCCESS(f"Message accepté par le serveur d'envoi pour {adresse}. Vérifier la boîte (et les indésirables)."))
