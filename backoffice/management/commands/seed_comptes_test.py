from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from memberships.models import Membership
from portals.models import ClientProfile
from roster.models import ConsultantProfile


PASSWORD_TEST = "test1234"
COMPTES_TEST = (
    ("admin", "admin@example.test", "SUPERADMIN", "Awa", "Admin"),
    ("bureau", "bureau@example.test", "BUREAU", "Moussa", "Bureau"),
    ("compta", "compta@example.test", "COMPTA", "Fatoumata", "Compta"),
    ("membre", "membre@example.test", "MEMBER", "Amadou", "Membre"),
    ("consultant", "consultant@example.test", "CONSULTANT", "Aminata", "Consultante"),
    ("client", "client@example.test", "CLIENT", "Mariam", "Pourvoyeuse"),
)

User = get_user_model()


class Command(BaseCommand):
    help = (
        "Crée les comptes de test locaux (DEBUG=True et base locale uniquement), sans envoyer d'email. "
        "Connexion par email; mot de passe commun: test1234. "
        "admin@example.test (admin, SUPERADMIN), bureau@example.test (bureau, BUREAU), "
        "compta@example.test (compta, COMPTA), membre@example.test (membre, MEMBER), "
        "consultant@example.test (consultant, CONSULTANT), "
        "client@example.test (client, CLIENT)."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError(
                "Refusé : seed_comptes_test est réservé au développement local (DEBUG=True)."
            )
        db_host = str(settings.DATABASES["default"].get("HOST") or "").strip().lower()
        if db_host not in {"", "localhost", "127.0.0.1", "::1"}:
            raise CommandError(
                "Refusé : seed_comptes_test ne fonctionne que sur une base hébergée localement."
            )

        now = timezone.now()
        today = timezone.localdate()
        utilisateurs = {}

        for username, email, role, first_name, last_name in COMPTES_TEST:
            user, _ = User.objects.get_or_create(email=email)
            user.username = username
            user.role = role
            user.first_name = first_name
            user.last_name = last_name
            user.is_active = True
            user.is_active_account = True
            user.is_staff = role == "SUPERADMIN"
            user.is_superuser = role == "SUPERADMIN"
            user.email_confirme_le = now
            user.donnees_acceptees_le = now
            user.set_password(PASSWORD_TEST)
            user.save()
            utilisateurs[role] = user

        for role in ("MEMBER", "CONSULTANT"):
            Membership.objects.update_or_create(
                user=utilisateurs[role],
                defaults={
                    "eligibilite_option": "OPTION1",
                    "statut": "VALIDE",
                    "date_activation": today,
                    "date_expiration": today + timedelta(days=365),
                },
            )

        ConsultantProfile.objects.update_or_create(
            user=utilisateurs["CONSULTANT"],
            defaults={
                "statut": "VALIDE",
                "titre_professionnel": "Consultante de test",
                "resume_public": "Profil local de test pour vérifier les parcours consultant.",
                "niveau_seniorite": "CONFIRME",
                "annees_experience_ees": 5,
                "secteurs_experience": "Environnement, social",
                "langues": "Français",
                "domaines_expertise": "Environnement et développement durable",
                "experience_geographique": "Bamako, Mali",
                "eligibilite_validee": True,
                "eligibilite_decision": "ELIGIBLE_OPTION1",
                "eligibilite_decidee_le": now,
                "date_validation": now,
                "statut_professionnel": "OUVERT",
                "publication_publique": True,
                "publication_acceptee_le": now,
            },
        )

        admin = utilisateurs["SUPERADMIN"]
        ClientProfile.objects.update_or_create(
            user=utilisateurs["CLIENT"],
            defaults={
                "statut_onboarding": "VALIDE",
                "nom_entreprise": "Organisation de test",
                "secteur_activite": "Test",
                "email_pro": utilisateurs["CLIENT"].email,
                "telephone_pro": "+22300000000",
                "nom_contact": "Mariam Pourvoyeuse",
                "fonction_contact": "Compte de test",
                "est_verifie": True,
                "valide_par": admin,
            },
        )

        self.stdout.write(self.style.SUCCESS("Comptes de test prêts :"))
        for username, email, role, *_ in COMPTES_TEST:
            self.stdout.write(f"  {username:12} {email:28} {role}")
        self.stdout.write(f"Mot de passe commun : {PASSWORD_TEST}")
        self.stdout.write("Aucun email n'a été envoyé; aucun contenu de démonstration n'a été créé.")
