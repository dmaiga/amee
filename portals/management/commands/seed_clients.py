"""DONNÉES DE DÉMONSTRATION. Ne pas utiliser en production.

Crée de faux pourvoyeurs d'emploi (Ecobank, Orange Mali...) pour tester les écrans, tous en
`@demo.amee.test`. Ce ne sont pas
de vrais clients de l'AMEE et ils ne doivent jamais être confondus avec eux.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from portals.models import ClientProfile
import secrets

User = get_user_model()


class Command(BaseCommand):
    help = "[DÉMO] Faux pourvoyeurs d'emploi de démonstration (auto-validés + en attente). Pas pour la production."

    def add_arguments(self, parser):
        parser.add_argument(
            "--password",
            help="Mot de passe par défaut des pourvoyeurs d'emploi créés (sinon mot de passe inconnu). Aucun email n'est envoyé.",
        )

    def handle(self, *args, password=None, **kwargs):

        # Tous les emails sont en @demo.amee.test: le domaine .test est réservé (RFC 2606),
        # il ne peut exister sur Internet. Aucun faux client ne peut donc ressembler à un vrai,
        # ni recevoir un vrai email. Le statut (validé / en attente) est donné explicitement.
        clients_data = [
            # AUTO VALIDES
            {
                "email": "ecobank@demo.amee.test",
                "auto_valide": True,
                "nom_entreprise": "Ecobank Mali",
                "secteur": "Banque",
                "contact": "Moussa Traore"
            },
            {
                "email": "orange@demo.amee.test",
                "auto_valide": True,
                "nom_entreprise": "Orange Mali",
                "secteur": "Télécommunication",
                "contact": "Fatoumata Diallo"
            },
            {
                "email": "africa-consulting@demo.amee.test",
                "auto_valide": True,
                "nom_entreprise": "Africa Consulting",
                "secteur": "Consulting",
                "contact": "Oumar Keita"
            },
            {
                "email": "mines@demo.amee.test",
                "auto_valide": True,
                "nom_entreprise": "Ministère des Mines",
                "secteur": "Institution publique",
                "contact": "Ibrahim Maiga"
            },
            {
                "email": "sonatel@demo.amee.test",
                "auto_valide": True,
                "nom_entreprise": "Sonatel Mali",
                "secteur": "Télécom",
                "contact": "Awa Konate"
            },

            # EN ATTENTE
            {
                "email": "startup-vision@demo.amee.test",
                "auto_valide": False,
                "nom_entreprise": "Startup Vision",
                "secteur": "Startup",
                "contact": "Amadou Coulibaly"
            },
            {
                "email": "global-trade@demo.amee.test",
                "auto_valide": False,
                "nom_entreprise": "Global Trade",
                "secteur": "Commerce",
                "contact": "Salimata Cisse"
            },
            {
                "email": "talent-recruit@demo.amee.test",
                "auto_valide": False,
                "nom_entreprise": "Talent Recruit",
                "secteur": "RH",
                "contact": "Boubacar Diarra"
            },
        ]

        for data in clients_data:

            email = data["email"].lower()

            if User.objects.filter(email=email).exists():
                self.stdout.write(f"{email} déjà existant.")
                continue

            auto_valide = data["auto_valide"]

            # Sans --password: mot de passe aléatoire inconnu (accès par « Mot de passe oublié »).
            mot_de_passe = password or secrets.token_urlsafe(32)

            user = User.objects.create_user(
                email=email,
                password=mot_de_passe,
                role="CLIENT",
                is_active=auto_valide,
            )

            ClientProfile.objects.create(
                user=user,
                email_pro=email,
                nom_entreprise=data["nom_entreprise"],
                secteur_activite=data["secteur"],
                nom_contact=data["contact"],
                telephone_pro="00000000",
                est_verifie=auto_valide,
                statut_onboarding="VALIDE" if auto_valide else "EN_ATTENTE",
            )

            status = "AUTO-VALIDÉ" if auto_valide else "EN ATTENTE"

            self.stdout.write(
                self.style.SUCCESS(f"{data['nom_entreprise']} -> {status}")
            )

        self.stdout.write(self.style.SUCCESS("Seed terminé avec succès."))