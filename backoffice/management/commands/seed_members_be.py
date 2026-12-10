from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, transaction
from django.contrib.auth import get_user_model
from tresorerie.services import TresorerieService, generate_member_id
from roster.models import ConsultantProfile, generer_id_consultant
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
    """Crée les comptes absents; ne modifie aucun compte déjà présent."""

    help = (
        "Seed des membres du Bureau (aucun email n'est jamais envoyé). "
        "Tout compte existant est ignoré sans aucune modification. "
        "Compte à créer: --password est obligatoire."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--confirmer-production",
            action="store_true",
            help="Obligatoire hors développement (DEBUG=False) pour créer des comptes : les adresses du seed "
                 "(@amee.com) sont des adresses de départ, pas celles des personnes.",
        )
        parser.add_argument(
            "--password",
            help="Mot de passe donné aux comptes créés par ce seed (obligatoire s'il y en a à créer).",
        )

    def handle(self, *args, password=None, confirmer_production=False, **kwargs):

        comptes_existants = {
            user.email: user
            for user in User.objects.filter(email__in=[e for _, e in MEMBRES])
        }
        existants = set(comptes_existants)
        a_creer = [email for _, email in MEMBRES if email not in existants]

        if a_creer and not password:
            raise CommandError(
                f"{len(a_creer)} compte(s) à créer ({', '.join(a_creer[:3])}{'...' if len(a_creer) > 3 else ''}): "
                "le paramètre --password est obligatoire. Aucune modification n'a été faite."
            )

        if a_creer and not settings.DEBUG and not confirmer_production:
            raise CommandError(
                f"{len(a_creer)} compte(s) seraient créés avec des adresses de départ en @amee.com, qui ne sont pas "
                "celles des personnes (et dont le domaine ne nous appartient pas : un e-mail de réinitialisation ou "
                "de notification partirait chez un inconnu). Si les vrais comptes existent déjà sous leur vraie adresse, "
                "ce seed créerait des doublons. Ajoutez --confirmer-production seulement si c'est voulu. "
                "Aucune modification n'a été faite."
            )

        admin = User.objects.filter(is_superuser=True).first()
        if a_creer and admin is None:
            raise CommandError("Un super administrateur est requis pour attribuer l'auteur des décisions. Aucune modification n'a été faite.")

        for nom_complet, email in MEMBRES:

            # -------------------------
            # COMPTE EXISTANT: rien n'est modifié hormis un identifiant membre manquant
            # -------------------------
            if email in existants:
                user = comptes_existants[email]
                if not user.id_membre_association:
                    user.id_membre_association = generate_member_id()
                    user.save(update_fields=["id_membre_association"])
                    self.stdout.write(f" {nom_complet}: compte déjà présent, identifiant complété")
                else:
                    self.stdout.write(f" {nom_complet}: compte déjà présent, ignoré sans modification")
                continue

            # -------------------------
            # SPLIT NOM
            # -------------------------
            parts = nom_complet.replace("Mme ", "").split(" ")
            first_name = parts[0]
            last_name = " ".join(parts[1:])

            # Toute la création d'un nouveau compte est atomique. Si l'adresse
            # apparaît entre le précontrôle et l'insertion, on la laisse intacte.
            with transaction.atomic():
                try:
                    with transaction.atomic():
                        user = User.objects.create(
                            email=email,
                            first_name=first_name,
                            last_name=last_name,
                            role="MEMBER",
                        )
                except IntegrityError:
                    self.stdout.write(f" {nom_complet}: compte apparu entre-temps, ignoré")
                    continue

                # ADHESION — envoyer_email=False est conservé jusqu'aux effets
                # de la transaction; ce seed n'envoie aucun courriel.
                TresorerieService.enregistrer_paiement(
                    user=admin,
                    data={
                        "type_transaction": "ENTREE",
                        "categorie": "ADHESION",
                        "montant": 5000,
                        "membre": user,
                        "email_payeur": user.email,
                        "description": "Seed BE",
                    },
                    envoyer_email=False,
                )

                # Le traitement d'adhésion peut poser un mot de passe inconnu;
                # on définit celui fourni uniquement pour ce nouveau compte.
                user.set_password(password)
                user.save(update_fields=["password"])

                # COTISATION: le service valide l'adhésion et ses dates.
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

                profil, _ = ConsultantProfile.objects.get_or_create(user=user)
                profil.decider_eligibilite(
                    "ELIGIBLE_OPTION1", par=admin,
                    commentaire="Initialisation du compte seed BE",
                )
                profil.date_validation = timezone.now()
                profil.valide_par = admin
                if not profil.id_consultant:
                    profil.id_consultant = generer_id_consultant()
                profil.save()

                # Transitions auditées sans appeler valider(), qui crée une
                # notification destinée à un compte utilisateur.
                from workflow.transitions import transition_status
                if profil.statut == "BROUILLON":
                    transition_status(profil, "SOUMIS", actor=admin, reason="Initialisation seed BE")
                if profil.statut == "SOUMIS":
                    transition_status(profil, "VALIDE", actor=admin, reason="Validation seed BE")
                elif profil.statut != "VALIDE":
                    raise CommandError(
                        f"État consultant inattendu pour le compte nouvellement créé {email}: {profil.statut}"
                    )

                user.role = "CONSULTANT"
                user.save(update_fields=["role"])

            self.stdout.write(self.style.SUCCESS(f" {nom_complet} créé"))

        self.stdout.write(self.style.SUCCESS(" Seed BE terminé"))
