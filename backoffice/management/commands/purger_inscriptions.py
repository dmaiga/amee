"""Purge les inscriptions abandonnées et le journal anti-abus.

- comptes jamais confirmés depuis plus de --jours-confirmation jours (7 par défaut);
- candidats confirmés qui n'ont jamais déposé de dossier depuis plus de --jours-dossier jours
  (60 par défaut) et ne se sont pas reconnectés;
- lignes du journal anti-abus de plus de 7 jours;
- abonnements à la newsletter jamais confirmés depuis plus de --jours-confirmation jours.

Seuls des comptes sans aucune trace métier (ni paiement, ni dossier, ni mission) sont supprimés.
À planifier chaque jour. Utiliser --dry-run pour voir sans supprimer.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import Tentative

User = get_user_model()


class Command(BaseCommand):
    help = "Supprime les inscriptions abandonnées et purge le journal anti-abus."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--jours-confirmation", type=int, default=7)
        parser.add_argument("--jours-dossier", type=int, default=60)

    def handle(self, *args, dry_run=False, jours_confirmation=7, jours_dossier=60, **options):
        maintenant = timezone.now()

        non_confirmes = User.objects.filter(
            email_confirme_le__isnull=True,
            role__in=["POURVOYEUR", "VISITEUR"],
            date_joined__lt=maintenant - timedelta(days=jours_confirmation),
            transactions__isnull=True,
            membership__isnull=True,
        )
        abandonnes = User.objects.filter(
            role="VISITEUR",
            email_confirme_le__lt=maintenant - timedelta(days=jours_dossier),
            membership__isnull=True,
            transactions__isnull=True,
        ).exclude(last_login__gte=maintenant - timedelta(days=jours_dossier))

        journal = Tentative.objects.filter(cree_le__lt=maintenant - timedelta(days=7))

        for libelle, queryset in (("non confirmés", non_confirmes), ("dossiers abandonnés", abandonnes)):
            n = queryset.count()
            self.stdout.write(f"{n} compte(s) {libelle}")
            if not dry_run:
                queryset.delete()

        n = journal.count()
        self.stdout.write(f"{n} ligne(s) du journal anti-abus")
        if not dry_run:
            journal.delete()

        # abonnements à la newsletter jamais confirmés: on ne garde pas l'adresse de quelqu'un qui n'a pas confirmé
        from web_public.models import AbonneNewsletter

        non_confirmes_newsletter = AbonneNewsletter.objects.filter(
            statut="EN_ATTENTE", cree_le__lt=maintenant - timedelta(days=jours_confirmation))
        n = non_confirmes_newsletter.count()
        self.stdout.write(f"{n} abonnement(s) newsletter jamais confirmé(s)")
        if not dry_run:
            non_confirmes_newsletter.delete()

        self.stdout.write(self.style.SUCCESS("Simulation terminée." if dry_run else "Purge terminée."))
