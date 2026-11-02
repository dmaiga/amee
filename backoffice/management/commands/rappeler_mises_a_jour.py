"""Rappelle aux consultants validés de vérifier leur profil.

Un consultant est rappelé quand sa dernière vérification (validation, enregistrement du dossier
ou bouton « Mon profil est à jour ») date de plus de RAPPEL_MISE_A_JOUR_MOIS mois (6 par défaut).
Le rappel est renouvelé tous les RAPPEL_INTERVALLE_JOURS jours, au plus RAPPEL_MAX fois: au-delà, le
Bureau en est informé par la sortie de la commande, mais le consultant n'est plus sollicité.

À planifier chaque semaine (voir docs/deploy.md). Utiliser --dry-run pour voir sans envoyer.
"""
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.urls import reverse
from django.utils import timezone

from amee.mailing import absolute_url, send_mail_logged
from portals.models import Notification
from quality_control.sanctions import ajouter_mois
from roster.models import ConsultantProfile


class Command(BaseCommand):
    help = "Envoie les rappels de mise à jour du profil aux consultants validés."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, dry_run=False, **options):
        maintenant = timezone.now()
        limite = ajouter_mois(maintenant, -settings.RAPPEL_MISE_A_JOUR_MOIS)
        depuis_dernier = maintenant - timedelta(days=settings.RAPPEL_INTERVALLE_JOURS)

        profils = ConsultantProfile.publies().select_related("user")
        rappeles = abandonnes = 0

        for profil in profils:
            derniere = profil.derniere_verification
            if derniere is None or derniere > limite:
                continue
            if profil.dernier_rappel_le and profil.dernier_rappel_le > depuis_dernier:
                continue
            if profil.nb_rappels >= settings.RAPPEL_MAX:
                abandonnes += 1
                self.stdout.write(f"{profil.user.email}: {profil.nb_rappels} rappels sans réponse")
                continue

            self.stdout.write(f"rappel à {profil.user.email}")
            rappeles += 1
            if dry_run:
                continue

            lien = reverse("roster_dashboard")
            Notification.objects.create(
                user=profil.user, type="ROSTER_VALIDE", url=lien,
                message="Votre profil roster n'a pas été vérifié depuis longtemps: confirmez qu'il est à jour.",
            )
            send_mail_logged(
                "Votre profil est-il à jour ? - AMEE",
                (
                    f"Bonjour {profil.user.first_name or ''},\n\n"
                    f"Les pourvoyeurs d'emploi consultent le roster de l'AMEE: vérifiez que votre profil est à jour "
                    f"(expérience, domaines, langues, disponibilité).\n\n"
                    f"Si rien n'a changé, un clic suffit (« Mon profil est à jour »); sinon modifiez-le :\n"
                    f"{absolute_url(lien)}\n\nL'équipe AMEE"
                ),
                profil.user.email,
            )
            profil.dernier_rappel_le = maintenant
            profil.nb_rappels += 1
            profil.save(update_fields=["dernier_rappel_le", "nb_rappels"])

        resume = f"{rappeles} rappel(s){' à envoyer' if dry_run else ' envoyé(s)'}, {abandonnes} consultant(s) sans réponse après {settings.RAPPEL_MAX} rappels."
        self.stdout.write(self.style.SUCCESS(resume))
