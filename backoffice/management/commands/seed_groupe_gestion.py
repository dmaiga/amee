from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from accounts.models import AccesGestion
from audit.services import enregistrer_evenement
from backoffice.seed_adresses import GROUPE_GESTION, MEMBRES_BUREAU

User = get_user_model()
NOMS = {email: nom for nom, email, _ in MEMBRES_BUREAU}


class Command(BaseCommand):
    help = (
        "Crée le groupe de gestion de départ : un SUPERADMIN, deux BUREAU, un COMPTA (adresses dans "
        "backoffice/seed_adresses.py, partagées avec les autres seeds). Les comptes absents sont créés sans mot de passe "
        "utilisable et sans e-mail : la personne utilise « Mot de passe oublié ». Un compte présent n'est pas modifié, "
        "il reçoit seulement son accès de gestion. Les adresses de départ (@amee.com) ne sont pas celles des personnes."
    )

    def add_arguments(self, parser):
        parser.add_argument("--confirmer-production", action="store_true",
                            help="Obligatoire hors développement (DEBUG=False) pour créer des comptes.")

    @transaction.atomic
    def handle(self, *args, confirmer_production=False, **options):
        absents = [e for e, _ in GROUPE_GESTION if not User.objects.filter(email=e).exists()]
        if absents and not settings.DEBUG and not confirmer_production:
            raise CommandError(
                f"{len(absents)} compte(s) seraient créés avec des adresses de départ (@amee.com). "
                "Si les vrais comptes existent sous leur vraie adresse, cela créerait des doublons. "
                "Ajoutez --confirmer-production seulement si c'est voulu. Aucune modification n'a été faite.")
        for email, role in GROUPE_GESTION:
            user = User.objects.filter(email=email).first()
            if user is None:
                prenom, _, nom = NOMS.get(email, email).replace("Mme ", "").partition(" ")
                user = User(email=email, first_name=prenom, last_name=nom, role="MEMBER")
                user.set_unusable_password()
                user.save()
                self.stdout.write(f" {email}: compte créé (sans mot de passe)")
            acces, cree = AccesGestion.objects.get_or_create(user=user, defaults={"role": role})
            if cree:
                enregistrer_evenement(domaine="GESTION", action="acces_accorde", objet=acces,
                                      instantane={"personne": email, "role": role, "actif": True}, details={"source": "seed"})
                self.stdout.write(self.style.SUCCESS(f" {email}: {role}"))
            else:
                self.stdout.write(f" {email}: accès déjà présent ({acces.role}), inchangé")
        self.stdout.write(self.style.SUCCESS(" Groupe de gestion prêt"))
