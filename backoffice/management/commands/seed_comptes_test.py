from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from cms.models import BoardMembership, BoardRole, Mandat
from memberships.models import Membership
from portals.models import PourvoyeurProfile
from roster.models import ConsultantProfile, DecisionEligibilite


PASSWORD_TEST = "test1234"
COMPTES_TEST = (
    ("admin", "admin@example.test", "SUPERADMIN", "Awa", "Admin"),
    ("bureau", "bureau@example.test", "BUREAU", "Moussa", "Bureau"),
    ("compta", "compta@example.test", "COMPTA", "Fatoumata", "Compta"),
    ("membre", "membre@example.test", "MEMBER", "Amadou", "Membre"),
    ("consultant", "consultant@example.test", "CONSULTANT", "Aminata", "Consultante"),
    ("pourvoyeur", "pourvoyeur@example.test", "POURVOYEUR", "Mariam", "Pourvoyeuse"),
)

User = get_user_model()


class Command(BaseCommand):
    help = (
        "Crée les comptes de test locaux (DEBUG=True et base locale uniquement), sans envoyer d'email. "
        "Connexion par email; mot de passe commun: test1234. "
        "admin@example.test (admin, SUPERADMIN), bureau@example.test (bureau, BUREAU), "
        "compta@example.test (compta, COMPTA), membre@example.test (membre, MEMBER), "
        "consultant@example.test (consultant, CONSULTANT), "
        "pourvoyeur@example.test (pourvoyeur, POURVOYEUR)."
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

        admin = utilisateurs["SUPERADMIN"]

        for role in ("BUREAU", "MEMBER", "CONSULTANT"):
            Membership.objects.update_or_create(
                user=utilisateurs[role],
                defaults={
                    "eligibilite_option": "OPTION1",
                    "statut": "VALIDE",
                    "date_activation": today,
                    "date_expiration": today + timedelta(days=365),
                },
            )

        consultant_defaults = {
            "statut": "VALIDE",
            "titre_professionnel": "Consultante de test",
            "resume_public": "Profil local de test pour vérifier les parcours consultant.",
            "niveau_seniorite": "CONFIRME",
            "annees_experience_ees": 5,
            "secteurs_experience": "Environnement, social",
            "langues": "Français",
            "domaines_expertise": "Environnement et développement durable",
            "experience_geographique": "Bamako, Mali",
            "date_validation": now,
            "valide_par": admin,
            "statut_professionnel": "OUVERT",
            "publication_publique": True,
            "publication_acceptee_le": now,
        }
        # Le compte Bureau fictif cumule les espaces pour vérifier le parcours
        # membre-consultant ↔ backoffice. Le seed reste strictement local.
        for role in ("BUREAU", "CONSULTANT"):
            profil, _ = ConsultantProfile.objects.update_or_create(
                user=utilisateurs[role],
                defaults=consultant_defaults,
            )
            if profil.eligibilite_decision != "ELIGIBLE_OPTION1":
                if profil.eligibilite_decision != "NON_EVALUEE":
                    profil.reinitialiser_eligibilite(
                        "Réinitialisation du profil fictif local", par=admin,
                    )
                profil.decider_eligibilite(
                    "ELIGIBLE_OPTION1",
                    par=admin,
                    commentaire="Profil fictif local de test",
                )
            if not profil.eligibilite_decidee_le or not profil.eligibilite_decidee_par_id:
                profil.eligibilite_decidee_le = now
                profil.eligibilite_decidee_par = admin
                profil.save(update_fields=["eligibilite_decidee_le", "eligibilite_decidee_par"])
            if not profil.decisions_eligibilite.exists():
                DecisionEligibilite.objects.create(
                    profil=profil,
                    decision=profil.eligibilite_decision,
                    commentaire="Profil fictif local de test",
                    evaluation=profil.evaluation_eligibilite.resultat,
                    organe_decision="BUREAU",
                    date_decision=today,
                    decide_par=admin,
                )

        mandat = Mandat.objects.filter(actif=True).first()
        if mandat is None:
            mandat = Mandat.objects.create(
                nom="Mandat de test local",
                date_debut=today,
                date_fin=today + timedelta(days=365),
                actif=True,
            )

        adhesion_bureau = utilisateurs["BUREAU"].membership
        suffixe = 1
        while True:
            titre_role_test = (
                "Accès de test multi-espace"
                if suffixe == 1
                else f"Accès de test multi-espace {suffixe}"
            )
            role_bureau_test, _ = BoardRole.objects.get_or_create(
                titre=titre_role_test,
                defaults={"ordre": 9000 + suffixe, "actif": True},
            )
            affectation = BoardMembership.objects.filter(
                mandat=mandat, role=role_bureau_test,
            ).first()
            if affectation is None or affectation.membership_id == adhesion_bureau.pk:
                break
            suffixe += 1
        BoardMembership.objects.get_or_create(
            membership=adhesion_bureau,
            mandat=mandat,
            role=role_bureau_test,
        )

        PourvoyeurProfile.objects.update_or_create(
            user=utilisateurs["POURVOYEUR"],
            defaults={
                "statut_onboarding": "VALIDE",
                "nom_entreprise": "Organisation de test",
                "secteur_activite": "Test",
                "email_pro": utilisateurs["POURVOYEUR"].email,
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
        self.stdout.write(
            "Le compte bureau teste aussi le parcours membre-consultant et son mandat fictif local."
        )
        self.stdout.write(
            "Aucun email n'a été envoyé; aucune mission ni contenu éditorial CMS n'a été créé."
        )
