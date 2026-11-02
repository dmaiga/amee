from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from tresorerie.services import TresorerieService
from memberships.models import Membership
from roster.models import ConsultantProfile
from datetime import timedelta

from django.utils import timezone

User = get_user_model()


MEMBRES = [
    ("Samballa Mady DIAKITE", "sm.diakite@amee.com"),
    ("Fousseyni T. TRAORE", "f.traore@amee.com"),
    ("Mamadou GABA", "m.gaba@amee.com"),
    ("N'Faly KONE", "n.kone@amee.com"),
    ("Soumaïla Seydou YALCOUYE", "s.yalcouye@amee.com"),
    ("Mme Mafing KONE", "m.kone@amee.com"),
    ("Ahmadou H. DICKO", "a.dicko@amee.com"),
    ("Sidiki DIAKITE", "s.diakite@amee.com"),
    ("Saran Niakoro DEMBELE", "s.dembele@amee.com"),
    ("Ibrahima CAMARA", "i.camara@amee.com"),
    ("Mme Assa CAMARA", "a.camara@amee.com"),
    ("Issa M. SIDIBE", "i.sidibe@amee.com"),
    ("Coumba dite Astan SANGARE", "c.sangare@amee.com"),
    ("Habiboulaye D. MAIGA", "h.maiga@amee.com"),
    ("Elisée SAYE", "e.saye@amee.com"),
    ("Lassana TRAORE", "l.traore@amee.com"),
    ("Hawa SIDIBE", "h.sidibe@amee.com"),
    ("Modibo DEMBELE", "m.dembele@amee.com"),
    ("Mme Assitan PLEA", "a.plea@amee.com"),
]


class Command(BaseCommand):
    help = (
        "Seed membres BE + validation consultant. Aucun email n'est envoyé. "
        "Avec --password, tous les comptes reçoivent ce mot de passe; sinon ils reçoivent "
        "un mot de passe inconnu (accès par « Mot de passe oublié »)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            help="Mot de passe par défaut des comptes créés ou mis à jour.",
        )

    def handle(self, *args, password=None, **kwargs):

        admin = User.objects.filter(is_superuser=True).first()

        for nom_complet, email in MEMBRES:

            # -------------------------
            # SPLIT NOM
            # -------------------------
            parts = nom_complet.replace("Mme ", "").split(" ")
            first_name = parts[0]
            last_name = " ".join(parts[1:])

            # -------------------------
            # ADHESION
            # -------------------------
            deja = User.objects.filter(email=email, id_membre_association__isnull=False).exists()

            if not deja:
                TresorerieService.enregistrer_paiement(
                    user=admin,
                    data={
                        "type_transaction": "ENTREE",
                        "categorie": "ADHESION",
                        "montant": 5000,
                        "email_payeur": email,
                        "description": "Seed BE",
                    },
                    envoyer_email=False,
                )

            user = User.objects.get(email=email)

            user.first_name = first_name
            user.last_name = last_name
            user.save()

            # -------------------------
            # COTISATION
            # -------------------------
            if not deja:
                TresorerieService.enregistrer_paiement(
                    user=admin,
                    data={
                        "type_transaction": "ENTREE",
                        "categorie": "COTISATION",
                        "montant": 10000,
                        "membre": user,
                        "description": "Cotisation BE",
                    },
                    envoyer_email=False,
                )

            # -------------------------
            # OVERRIDE MEMBERSHIP
            # -------------------------
            membership = Membership.objects.get(user=user)

            membership.statut = "VALIDE"
            membership.date_activation = timezone.now().date()
            membership.date_expiration = timezone.now().date() + timedelta(days=365)
            membership.save()

            # -------------------------
            # CONSULTANT PROFILE
            # -------------------------
            profil, _ = ConsultantProfile.objects.get_or_create(
                user=user,
                defaults={
                    "statut": "VALIDE",
                    "eligibilite_validee": True,
                    "date_validation": timezone.now(),
                    "est_disponible": True,
                }
            )

            # -------------------------
            # FORCE VALIDATION
            # -------------------------
            profil.statut = "VALIDE"
            profil.eligibilite_validee = True
            profil.date_validation = timezone.now()
            profil.save()

            # -------------------------
            # ROLE FINAL
            # -------------------------
            user.role = "CONSULTANT"
            if password:
                user.set_password(password)
            user.save()

            self.stdout.write(self.style.SUCCESS(f" {nom_complet} OK"))

        self.stdout.write(self.style.SUCCESS(" Seed complet BE + consultants"))