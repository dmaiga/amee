from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from tresorerie.services import TresorerieService
from memberships.models import Membership
from roster.models import ConsultantProfile, generer_id_consultant
from datetime import timedelta

from django.utils import timezone

from backoffice.management.commands.corriger_ids_membres import _date_adhesion
from tresorerie.services import generate_member_id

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
        "Seed des membres du Bureau (aucun email n'est jamais envoyé). "
        "Compte existant: seul l'identifiant membre est complété, rien d'autre n'est modifié "
        "(mot de passe compris). Compte à créer: --password est obligatoire."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            help="Mot de passe donné aux comptes créés par ce seed (obligatoire s'il y en a à créer).",
        )

    def handle(self, *args, password=None, **kwargs):

        existants = {u.email: u for u in User.objects.filter(email__in=[e for _, e in MEMBRES])}
        a_creer = [email for _, email in MEMBRES if email not in existants]

        if a_creer and not password:
            raise CommandError(
                f"{len(a_creer)} compte(s) à créer ({', '.join(a_creer[:3])}{'...' if len(a_creer) > 3 else ''}): "
                "le paramètre --password est obligatoire. Aucune modification n'a été faite."
            )

        admin = User.objects.filter(is_superuser=True).first()

        for nom_complet, email in MEMBRES:

            # -------------------------
            # COMPTE EXISTANT: idempotent, seul l'identifiant membre est complété
            # -------------------------
            if email in existants:
                user = existants[email]
                if user.id_membre_association:
                    self.stdout.write(f" {nom_complet}: déjà en place")
                else:
                    user.id_membre_association = generate_member_id(year=_date_adhesion(user).year)
                    user.save(update_fields=["id_membre_association"])
                    self.stdout.write(self.style.SUCCESS(f" {nom_complet}: identifiant {user.id_membre_association}"))
                continue

            # -------------------------
            # SPLIT NOM
            # -------------------------
            parts = nom_complet.replace("Mme ", "").split(" ")
            first_name = parts[0]
            last_name = " ".join(parts[1:])

            # -------------------------
            # ADHESION
            # -------------------------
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
            user.set_password(password)
            user.save()

            # -------------------------
            # COTISATION
            # -------------------------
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
            # CONSULTANT PROFILE (validé)
            # -------------------------
            profil, _ = ConsultantProfile.objects.get_or_create(user=user)
            profil.statut = "VALIDE"
            profil.eligibilite_validee = True
            profil.eligibilite_decision = "ELIGIBLE_OPTION1"
            profil.eligibilite_decidee_le = timezone.now()
            profil.date_validation = timezone.now()
            if not profil.id_consultant:
                profil.id_consultant = generer_id_consultant()
            profil.save()

            # -------------------------
            # ROLE FINAL
            # -------------------------
            user.role = "CONSULTANT"
            user.save(update_fields=["role"])

            self.stdout.write(self.style.SUCCESS(f" {nom_complet} créé"))

        self.stdout.write(self.style.SUCCESS(" Seed BE terminé"))
