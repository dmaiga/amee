from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from backoffice.seed_adresses import MEMBRES_BUREAU
from cms.models import BoardMembership, BoardRole, Mandat

User = get_user_model()


MAPPING = [(email, fonction) for _nom, email, fonction in MEMBRES_BUREAU]


class Command(BaseCommand):
    help = "Seed Board Membership"

    def handle(self, *args, **kwargs):

        mandat = Mandat.objects.filter(actif=True).first()

        if not mandat:
            self.stdout.write(self.style.ERROR(" Aucun mandat actif"))
            return

        for email, role_name in MAPPING:

            try:
                user = User.objects.get(email=email)
                role = BoardRole.objects.get(titre=role_name)

                membership = user.membership  # important

                obj, created = BoardMembership.objects.get_or_create(
                    membership=membership,
                    mandat=mandat,
                    role=role
                )

                if created:
                    self.stdout.write(self.style.SUCCESS(f"{email} -> {role_name}"))
                else:
                    self.stdout.write(f" Existe déjà : {email}")

            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f" User introuvable: {email}"))

            except BoardRole.DoesNotExist:
                self.stdout.write(self.style.ERROR(f" Role introuvable: {role_name}"))

        self.stdout.write(self.style.SUCCESS("Seed BoardMembership terminé"))