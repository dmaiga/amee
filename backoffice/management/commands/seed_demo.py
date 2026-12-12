"""Données de démonstration pour les revues UI/UX : consultants, pourvoyeurs, appels, candidatures, invitations,
mises en relation, messages, notifications, contenus, tickets, paiements.

Réservé au développement local (DEBUG=True, base locale). Aucun e-mail n'est envoyé. Mot de passe commun : test1234.
Les comptes de démonstration ont une adresse en `@demo.example.test` ; `--reset` les supprime avant de recréer.
Relançable sans doublon.
"""
import io
import random
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from audit.models import AuditEvent
from cms.models import Article, Opportunity
from interactions.models import ContactRequest, DemandeContact
from memberships.models import Membership
from messagerie.models import Conversation, Message
from missions.models import Mission, MissionApplication
from portals.models import Notification, PourvoyeurProfile
from quality_control.models import Feedback, IncidentReview, Signalement
from roster.models import (
    CatalogProposal,
    ConsultantExpertise, ConsultantLangue, ConsultantProfile, ConsultantSecteur, ConsultantZoneGeographique,
    Expertise, Langue, SecteurActivite, ZoneGeographique, generer_id_consultant,
)
from tickets.models import Ticket, TicketMessage

User = get_user_model()
DOMAINE = "demo.example.test"
MOT_DE_PASSE = "test1234"

CONSULTANTS = (
    ("Aminata", "Coulibaly", "Experte en évaluation d'impact environnemental et social", "SENIOR", 12),
    ("Moussa", "Traoré", "Hydrogéologue, études de ressources en eau", "EXPERT", 18),
    ("Fatoumata", "Diallo", "Spécialiste des plans de gestion environnementale et sociale", "CONFIRME", 7),
    ("Ibrahima", "Keïta", "Ingénieur environnement, secteur minier", "SENIOR", 11),
    ("Mariam", "Sangaré", "Sociologue, consultations publiques et réinstallation", "CONFIRME", 8),
    ("Oumar", "Sidibé", "Expert en audit environnemental industriel", "EXPERT", 20),
    ("Aïssata", "Doumbia", "Biologiste, diagnostic de biodiversité", "CONFIRME", 6),
    ("Seydou", "Maïga", "Spécialiste changement climatique et adaptation", "SENIOR", 10),
    ("Kadiatou", "Camara", "Chargée d'études d'impact, infrastructures routières", "JUNIOR", 3),
    ("Boubacar", "Cissé", "Géographe, cartographie et SIG environnemental", "CONFIRME", 9),
    ("Nana", "Konaté", "Juriste en droit de l'environnement", "SENIOR", 13),
    ("Adama", "Bagayoko", "Ingénieur agronome, agriculture durable", "CONFIRME", 7),
    ("Salimata", "Dembélé", "Experte en gestion des déchets et assainissement", "SENIOR", 12),
    ("Lassine", "Samaké", "Évaluateur en santé et sécurité au travail", "CONFIRME", 6),
    ("Rokia", "Touré", "Spécialiste genre et inclusion sociale", "CONFIRME", 8),
    ("Mamadou", "Fofana", "Expert énergies renouvelables, études d'impact", "SENIOR", 14),
    ("Djénéba", "Berthé", "Chargée de suivi-évaluation de projets", "JUNIOR", 2),
    ("Yacouba", "Sow", "Pédologue, restauration des terres dégradées", "CONFIRME", 9),
    ("Hawa", "Ouologuem", "Experte en gestion des ressources naturelles", "SENIOR", 15),
    ("Tidiane", "Diarra", "Ingénieur génie rural et irrigation", "CONFIRME", 10),
    ("Binta", "Cissoko", "Consultante en responsabilité sociale des entreprises", "SENIOR", 11),
    ("Cheick", "Haïdara", "Expert qualité de l'air et nuisances", "CONFIRME", 7),
    ("Assitan", "Kanouté", "Écologue, zones humides et pêche", "SENIOR", 12),
    ("Souleymane", "Guindo", "Spécialiste prévention des risques industriels", "EXPERT", 19),
)
PRIVES = {"Rokia", "Cheick", "Binta"}          # profils privés
INDISPONIBLES = {"Mamadou", "Lassine"}          # profil publié mais indisponible
RECOMMANDES = {"Aminata", "Moussa", "Oumar", "Hawa"}
MEMBRES = (("Awa", "Maïga"), ("Daouda", "Sacko"), ("Fanta", "Koné"), ("Gaoussou", "Dramé"), ("Habib", "Tangara"))
POURVOYEURS = (
    ("Sahel Mining SA", "Mines", "Kadidia Sylla", "Responsable QHSE"),
    ("Direction Nationale de l'Assainissement", "Administration publique", "Amadou Bah", "Chef de division"),
    ("Banque de Développement du Sahel", "Finance", "Lala Doucouré", "Chargée de sauvegardes"),
    ("AgriVert Mali", "Agriculture", "Issa Tounkara", "Directeur des opérations"),
    ("Énergies Solaires du Niger", "Énergie", "Maimouna Kassambara", "Responsable développement"),
)
MISSIONS = (
    ("Étude d'impact environnemental et social d'une mine d'or", "Mines", "ACTIVE", "PUBLIQUE", "SENIOR", 45, 8500000),
    ("Audit environnemental d'une unité de transformation agroalimentaire", "Agriculture", "ACTIVE", "PUBLIQUE", "CONFIRME", 20, 3200000),
    ("Plan de gestion environnementale d'un projet routier", "Infrastructures", "ACTIVE", "PUBLIQUE", "CONFIRME", 30, 5400000),
    ("Diagnostic de la biodiversité d'une zone humide", "Biodiversité", "ACTIVE", "PRIVEE", "SENIOR", 25, 4100000),
    ("Évaluation environnementale stratégique d'un programme d'irrigation", "Eau", "TERMINEE", "PUBLIQUE", "EXPERT", 60, 9800000),
    ("Réinstallation des populations : plan et consultations", "Social", "TERMINEE", "PUBLIQUE", "SENIOR", 40, 6200000),
    ("Appui à la rédaction d'une politique de sauvegardes", "Gouvernance", "BROUILLON", "PUBLIQUE", "CONFIRME", 15, 2000000),
    ("Suivi environnemental d'une centrale solaire", "Énergie", "ANNULEE", "PUBLIQUE", "CONFIRME", 35, 4700000),
)


def _avatar(initiales, graine):
    from PIL import Image, ImageDraw
    couleurs = ["#297F29", "#174D3A", "#B45309", "#1D4ED8", "#9333EA", "#BE123C", "#0F766E", "#475569"]
    image = Image.new("RGB", (600, 600), couleurs[graine % len(couleurs)])
    ImageDraw.Draw(image).text((230, 270), initiales, fill="white")
    sortie = io.BytesIO()
    image.save(sortie, "JPEG", quality=80)
    return ContentFile(sortie.getvalue(), name=f"{initiales.lower()}.jpg")


class Command(BaseCommand):
    help = "Jeu de données de démonstration (local uniquement) pour les revues UI/UX."

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Supprime les comptes de démonstration avant de recréer.")

    def handle(self, *args, reset=False, **options):
        if not settings.DEBUG:
            raise CommandError("Refusé : seed_demo est réservé au développement local (DEBUG=True).")
        hote = str(settings.DATABASES["default"].get("HOST") or "").strip().lower()
        if hote not in {"", "localhost", "127.0.0.1", "::1"}:
            raise CommandError("Refusé : seed_demo ne fonctionne que sur une base hébergée localement.")
        call_command("seed_comptes_test", verbosity=0)
        if reset:
            User.objects.filter(email__endswith="@" + DOMAINE).delete()
        random.seed(2026)
        with transaction.atomic():
            admin = User.objects.get(email="admin@example.test")
            consultants = self._consultants(admin)
            membres = self._membres()
            pourvoyeurs = self._pourvoyeurs(admin)
            consultants_test = User.objects.filter(email__in=["consultant@example.test", "bureau@example.test"])
            tout_consultant = consultants + list(consultants_test)
            test_rh = User.objects.get(email="pourvoyeur@example.test")
            self._activite_pourvoyeur(test_rh, tout_consultant, "Organisation de test")
            for rh in pourvoyeurs:
                self._activite_pourvoyeur(rh, tout_consultant, rh.pourvoyeur_profile.nom_entreprise)
            self._reseau(User.objects.get(email="consultant@example.test"), consultants)
            self._messages(User.objects.get(email="consultant@example.test"), test_rh, consultants)
            self._contenus(admin)
            self._tickets(membres + consultants[:3], admin)
            self._paiements(admin, membres)
            self._qualite(admin)
            self._propositions(consultants)
        self.stdout.write(self.style.SUCCESS(
            f"Démo prête : {len(consultants)} consultants (dont {len(PRIVES)} privés), {len(membres)} membres, "
            f"{len(pourvoyeurs) + 1} pourvoyeurs. Connexion : admin@example.test, bureau@example.test, "
            f"consultant@example.test, pourvoyeur@example.test, membre@example.test (mot de passe {MOT_DE_PASSE})."))

    # ----- comptes -----
    def _utilisateur(self, prenom, nom, role, **extra):
        brut = f"{prenom}.{nom}".lower()
        for avant, apres in (("é", "e"), ("è", "e"), ("ï", "i"), ("ë", "e"), ("ô", "o"), ("'", ""), (" ", "")):
            brut = brut.replace(avant, apres)
        email = f"{brut}@{DOMAINE}"
        user, cree = User.objects.get_or_create(email=email, defaults=dict(
            first_name=prenom, last_name=nom, role=role, is_active=True, is_active_account=True,
            email_confirme_le=timezone.now(), phone="+22370%06d" % random.randint(0, 999999),
            pays_residence="Mali", nationalite="Malienne", **extra))
        if cree:
            user.set_password(MOT_DE_PASSE)
            user.save()
        return user

    def _consultants(self, admin):
        secteurs = list(SecteurActivite.objects.all())
        expertises = list(Expertise.objects.all())
        zones = list(ZoneGeographique.objects.all())
        langues = list(Langue.objects.all())
        aujourd_hui = timezone.localdate()
        resultat = []
        for i, (prenom, nom, titre, niveau, annees) in enumerate(CONSULTANTS):
            user = self._utilisateur(prenom, nom, "CONSULTANT", profil_prive=prenom in PRIVES)
            if not user.photo and i % 3 != 2:
                user.photo.save(f"{prenom}.jpg", _avatar(prenom[0] + nom[0], i), save=True)
            Membership.objects.get_or_create(user=user, defaults=dict(
                eligibilite_option="OPTION1", statut="VALIDE", date_activation=aujourd_hui - timedelta(days=60 + i * 9),
                date_expiration=aujourd_hui + timedelta(days=300 - i * 5)))
            profil, cree = ConsultantProfile.objects.get_or_create(user=user, defaults=dict(
                statut="VALIDE", titre_professionnel=titre, niveau_seniorite=niveau, annees_experience_ees=annees,
                resume_public=f"{titre}. {annees} ans d'expérience en évaluations environnementales et sociales au Mali "
                              "et en Afrique de l'Ouest : études d'impact, audits, plans de gestion, suivi de conformité.",
                domaines_expertise="Évaluation environnementale", langues="Français", statut_professionnel="OUVERT",
                est_disponible=prenom not in INDISPONIBLES, recommande_amee=prenom in RECOMMANDES,
                date_validation=timezone.now() - timedelta(days=30 + i), valide_par=admin,
                id_consultant=generer_id_consultant(), email_professionnel=user.email,
                telephone_professionnel=user.phone, lien_linkedin=f"https://linkedin.com/in/{prenom.lower()}-{nom.lower()}"))
            if cree:
                for terme in random.sample(expertises, 3):
                    ConsultantExpertise.objects.create(profil=profil, expertise=terme, niveau_declare="AUTONOME",
                                                       annees_experience=random.randint(2, annees), partage_pourvoyeur=True)
                for terme in random.sample(secteurs, 2):
                    ConsultantSecteur.objects.create(profil=profil, secteur=terme, partage_pourvoyeur=True)
                for terme in random.sample(zones, 2):
                    ConsultantZoneGeographique.objects.create(profil=profil, zone=terme, partage_pourvoyeur=True)
                for terme in langues[:2]:
                    ConsultantLangue.objects.create(profil=profil, langue=terme, niveau_declare="COURANT", partage_pourvoyeur=True)
            resultat.append(user)
        return resultat

    def _membres(self):
        aujourd_hui = timezone.localdate()
        resultat = []
        for i, (prenom, nom) in enumerate(MEMBRES):
            user = self._utilisateur(prenom, nom, "MEMBER")
            Membership.objects.get_or_create(user=user, defaults=dict(
                eligibilite_option="OPTION1", statut="VALIDE", date_activation=aujourd_hui - timedelta(days=100 - i * 7),
                date_expiration=aujourd_hui + timedelta(days=265 + i * 3)))
            resultat.append(user)
        return resultat

    def _pourvoyeurs(self, admin):
        resultat = []
        for nom_entreprise, secteur, contact, fonction in POURVOYEURS:
            prenom, _, nom = contact.partition(" ")
            user = self._utilisateur(prenom, nom, "POURVOYEUR")
            PourvoyeurProfile.objects.get_or_create(user=user, defaults=dict(
                nom_entreprise=nom_entreprise, secteur_activite=secteur, email_pro=user.email, telephone_pro=user.phone,
                nom_contact=contact, fonction_contact=fonction, est_verifie=True, statut_onboarding="VALIDE", valide_par=admin))
            resultat.append(user)
        return resultat

    # ----- activité des pourvoyeurs -----
    def _activite_pourvoyeur(self, rh, consultants, nom_entreprise):
        if Mission.objects.filter(pourvoyeur=rh).exists():
            return
        maintenant = timezone.now()
        pool = [c for c in consultants if not c.profil_prive]
        missions = []
        for k, (titre, domaine, statut, type_pub, niveau, jours, budget) in enumerate(random.sample(MISSIONS, 5)):
            missions.append(Mission.objects.create(
                pourvoyeur=rh, titre=titre, description=f"{nom_entreprise} recherche un consultant pour : {titre.lower()}. "
                "Le consultant réalisera les analyses, rédigera les livrables et présentera les résultats aux parties prenantes.",
                objectifs="Conformité réglementaire et acceptabilité sociale du projet.",
                livrables_attendus="Rapport provisoire, rapport final, résumé non technique.",
                domaine=domaine, statut=statut, type_publication=type_pub, niveau_experience_requis=niveau,
                mode_travail=random.choice(["PRESENTIEL", "HYBRIDE", "DISTANCIEL"]), localisation="Bamako, Mali",
                duree_estimee_jours=jours, budget_estime=budget, devise="XOF",
                publie_le=maintenant - timedelta(days=5 + k * 6), date_fin=maintenant.date() + timedelta(days=30 + k * 5)))
        for k, mission in enumerate(missions):
            if mission.statut == "BROUILLON":
                continue
            candidats = random.sample(pool, min(len(pool), 2 + k % 4))
            for j, consultant in enumerate(candidats):
                statut = ["EN_ATTENTE", "RETENU", "REFUSE", "EN_ATTENTE"][j % 4]
                if mission.statut != "ACTIVE" and statut == "EN_ATTENTE":
                    statut = "MISSION_CLOTUREE"
                application = MissionApplication.objects.create(
                    mission=mission, consultant=consultant, statut=statut,
                    message="Je suis intéressé par cet appel : mon expérience correspond aux besoins décrits.")
                if statut == "RETENU":
                    etat = {"ACTIVE": "ENVOYE", "TERMINEE": "MISSION_TERMINEE"}.get(mission.statut, "MISSION_CONFIRME")
                    contact = ContactRequest.objects.create(
                        initie_par="POURVOYEUR", pourvoyeur=rh, consultant=consultant, mission=mission,
                        application=application, message="Nous vous invitons à rejoindre cette mission.", statut=etat)
                    if etat == "MISSION_TERMINEE":
                        Feedback.objects.create(pourvoyeur=rh, contact_request=contact, application=application,
                                                note=random.choice([4, 5, 5, 3]), commentaire="Travail rigoureux et livrables dans les délais.")
            # invitation directe
        for consultant in random.sample(pool, 4):
            mission = random.choice([m for m in missions if m.statut == "ACTIVE"] or missions)
            etat = random.choice(["ENVOYE", "MISSION_CONFIRME", "REFUSE", "ENVOYE"])
            if ContactRequest.objects.filter(pourvoyeur=rh, consultant=consultant, mission=mission).exists():
                continue
            ContactRequest.objects.create(initie_par="POURVOYEUR", pourvoyeur=rh, consultant=consultant, mission=mission,
                                          message="Votre profil correspond à notre besoin.", statut=etat)
        for consultant in random.sample(pool, 5):
            if DemandeContact.objects.filter(demandeur=rh, destinataire=consultant, statut__in=["EN_ATTENTE", "ACCEPTEE"]).exists():
                continue
            statut = random.choice(["EN_ATTENTE", "ACCEPTEE", "ACCEPTEE", "REFUSEE"])
            DemandeContact.objects.create(
                demandeur=rh, destinataire=consultant, statut=statut, message="Nous aimerions échanger sur une prochaine mission.",
                repondu_le=None if statut == "EN_ATTENTE" else maintenant - timedelta(days=2))
        Notification.objects.create(user=rh, type="MISSION_APPLICATION", is_read=False,
                                    message="Nouvelle candidature reçue sur un de vos appels à mission.", url="/portals/pourvoyeur/missions/")
        Notification.objects.create(user=rh, type="CONTACT_RESPONSE", is_read=False,
                                    message="Un consultant a répondu à votre invitation.", url="/portals/pourvoyeur/suivi/invitations/")

    # ----- réseau et messagerie -----
    def _reseau(self, moi, consultants):
        pool = [c for c in consultants if not c.profil_prive]
        for k, autre in enumerate(pool[:6]):
            if DemandeContact.objects.filter(demandeur=moi, destinataire=autre).exists() or \
               DemandeContact.objects.filter(demandeur=autre, destinataire=moi).exists():
                continue
            if k < 3:
                DemandeContact.objects.create(demandeur=moi, destinataire=autre, statut="ACCEPTEE", repondu_le=timezone.now())
            elif k == 3:
                DemandeContact.objects.create(demandeur=moi, destinataire=autre, statut="EN_ATTENTE", message="Ravi d'échanger.")
            else:
                DemandeContact.objects.create(demandeur=autre, destinataire=moi, statut="EN_ATTENTE",
                                              message="Nous avons travaillé sur des sujets proches, je serais ravi d'échanger.")
        Notification.objects.get_or_create(user=moi, type="NEW_SOLLICITATION", message="Nouvelle demande de mise en relation.",
                                           defaults={"url": "/portals/espace/mises-en-contact/"})

    def _messages(self, consultant, rh, consultants):
        from messagerie.services import conversation_entre
        DemandeContact.objects.get_or_create(demandeur=rh, destinataire=consultant, statut="ACCEPTEE",
                                             defaults={"repondu_le": timezone.now()})
        fils = [
            (rh, consultant, [(rh, "Bonjour, votre profil nous intéresse pour une étude d'impact. Êtes-vous disponible en février ?", True),
                              (consultant, "Bonjour, oui, je suis disponible à partir du 10 février. Pouvez-vous m'envoyer les termes de référence ?", True),
                              (rh, "Bien sûr, je vous les envoie aujourd'hui. Merci pour votre réactivité.", False)]),
        ]
        liés = [d.destinataire for d in DemandeContact.objects.filter(demandeur=consultant, statut="ACCEPTEE")][:3]
        for autre in liés:
            fils.append((consultant, autre, [(autre, f"Bonjour, ravi d'être en relation avec vous, {consultant.first_name}.", True),
                                             (consultant, "Moi aussi ! N'hésitez pas si une mission vous semble adaptée à mon profil.", True),
                                             (autre, "Entendu, je pense à vous pour un appel qui sort le mois prochain.", False)]))
        for a, b, echanges in fils:
            conversation = conversation_entre(a, b, creer=True)
            if conversation.messages.exists():
                continue
            for auteur, texte, lu in echanges:
                Message.objects.create(conversation=conversation, auteur=auteur, texte=texte,
                                       lu_le=timezone.now() if lu else None)
            conversation.dernier_message_le = timezone.now()
            conversation.save(update_fields=["dernier_message_le"])

    # ----- contenus, assistance, paiements -----
    def _contenus(self, admin):
        if Article.objects.filter(titre__startswith="[Démo]").exists():
            return
        maintenant = timezone.now()
        for k, (titre, type_) in enumerate((
            ("Atelier de renforcement des capacités en évaluation environnementale", "EVENEMENT"),
            ("Nouvelle réglementation sur les études d'impact : ce qui change", "ACTUALITE"),
            ("Appel à contributions pour la conférence annuelle", "APPEL"),
            ("Communiqué : assemblée générale de l'association", "COMMUNIQUE"),
            ("Formation : suivi-évaluation des plans de gestion", "FORMATION"),
        )):
            Article.objects.create(titre=f"[Démo] {titre}", type=type_, publie=True, a_la_une=k == 0, publie_par=admin,
                                   date_publication=maintenant - timedelta(days=k * 4),
                                   contenu="Le Bureau de l'association informe les membres. " * 12)
        Article.objects.create(titre="[Démo] Article en préparation", type="ACTUALITE", publie=False, publie_par=admin,
                               contenu="Brouillon en cours de rédaction.")
        for k, (titre, type_) in enumerate((("Chargé d'études environnementales", "EMPLOI"),
                                            ("Stage en suivi-évaluation", "STAGE"),
                                            ("Appel d'offres : audit environnemental", "APPEL_OFFRE"))):
            Opportunity.objects.create(titre=f"[Démo] {titre}", type=type_, publie=True, publie_par=admin,
                                       description="Description détaillée de l'opportunité et des conditions. " * 6,
                                       date_limite=maintenant.date() + timedelta(days=15 + k * 10), reserve_aux_membres=k == 1,
                                       date_publication=maintenant - timedelta(days=k * 3))

    def _tickets(self, utilisateurs, admin):
        if Ticket.objects.filter(sujet__startswith="[Démo]").exists():
            return
        sujets = (("Je n'arrive pas à modifier ma photo", "PROBLEME", "OUVERT"), ("Question sur la cotisation annuelle", "PAIEMENT", "EN_COURS"),
                  ("Mon profil n'apparaît pas dans l'annuaire", "COMPTE", "RESOLU"), ("Comment candidater à un appel ?", "QUESTION", "OUVERT"))
        for user, (sujet, categorie, statut) in zip(utilisateurs, sujets):
            ticket = Ticket.objects.create(sujet=f"[Démo] {sujet}", categorie=categorie, statut=statut, utilisateur=user, ouvert_par=user)
            TicketMessage.objects.create(ticket=ticket, auteur=user, texte="Bonjour, pouvez-vous m'aider sur ce point ? Merci d'avance.")
            if statut != "OUVERT":
                TicketMessage.objects.create(ticket=ticket, auteur=admin, texte="Bonjour, nous regardons cela et revenons vers vous rapidement.")

    def _paiements(self, admin, membres):
        from tresorerie.models import Transaction
        from tresorerie.services import TresorerieService
        if Transaction.objects.filter(description__startswith="[Démo]").exists():
            return
        try:
            for membre in membres:
                for categorie, montant in (("ADHESION", 5000), ("COTISATION", 10000)):
                    TresorerieService.enregistrer_paiement(admin, {
                        "type_transaction": "ENTREE", "categorie": categorie, "montant": montant, "membre": membre,
                        "email_payeur": membre.email, "description": f"[Démo] {categorie.lower()}"}, envoyer_email=False)
            for categorie, montant, libelle in (("EVENEMENT", 150000, "Location de salle"), ("FONCTIONNEMENT", 45000, "Frais de bureau")):
                TresorerieService.enregistrer_paiement(admin, {
                    "type_transaction": "SORTIE", "categorie": categorie, "montant": montant,
                    "description": f"[Démo] {libelle}"}, envoyer_email=False)
        except Exception as erreur:  # les paiements ne doivent pas empêcher le reste de la démonstration
            self.stdout.write(self.style.WARNING(f"Paiements de démonstration ignorés : {erreur}"))

    # ----- qualité : signalements, incidents, sanctions -----
    def _qualite(self, admin):
        """Un incident à chaque étape du parcours : ouvert, enquête, analyse, clos sans suite, avec sanction 1, 2 et 3."""
        from quality_control.signalements import creer_signalement

        if Signalement.objects.exists():
            return
        contacts = list(ContactRequest.objects.filter(
            statut__in=["MISSION_CONFIRME", "MISSION_TERMINEE"], pourvoyeur__isnull=False, consultant__isnull=False,
        ).select_related("pourvoyeur", "consultant", "mission")[:12])
        faits = (
            ("COMPORTEMENT", "Le consultant a tenu des propos déplacés lors de la réunion de cadrage avec l'équipe."),
            ("TRAVAIL", "Les livrables remis ne correspondent pas au cahier des charges, malgré deux relances."),
            ("ENGAGEMENT", "Le paiement convenu n'a pas été versé dans le délai prévu au contrat."),
            ("CONFORMITE", "Des données du client ont été partagées sans autorisation avec un tiers."),
            ("AUTRE", "Désaccord persistant sur le périmètre de la mission, sans issue après médiation."),
            ("TRAVAIL", "Rapport rendu avec trois semaines de retard et sans explication."),
        )
        etapes = ("OUVERT", "OUVERT", "ENQUETE", "ANALYSE", "SANS_SUITE", "S1", "S2", "S3")
        for contact, (categorie, texte), etape in zip(contacts, faits * 2, etapes):
            auteur = contact.pourvoyeur if len(texte) % 2 else contact.consultant
            try:
                signalement = creer_signalement(auteur, contact, categorie, texte)
            except Exception:
                continue
            incident = signalement.incident
            if etape in ("ENQUETE", "ANALYSE", "SANS_SUITE", "S1", "S2", "S3"):
                incident.enqueteur = admin
                incident.statut = "ENQUETE"
                incident.save(update_fields=["enqueteur", "statut"])
                incident.journaliser(admin, "AFFECTATION", admin.email)
            if etape == "ANALYSE":
                incident.statut = "ANALYSE"
                incident.rapport_enquete = "Entretiens menés avec les deux parties ; pièces demandées."
                incident.save(update_fields=["statut", "rapport_enquete"])
            elif etape == "SANS_SUITE":
                incident.statut = "CLOTURE"
                incident.decision = "SANS_SUITE"
                incident.rapport_enquete = "Les faits ne sont pas établis."
                incident.date_cloture = timezone.now()
                incident.save(update_fields=["statut", "decision", "rapport_enquete", "date_cloture"])
                incident.journaliser(admin, "CLOTURE_SANS_SUITE", "Faits non établis")
            elif etape in ("S1", "S2", "S3"):
                incident.rapport_enquete = "Faits confirmés par les pièces et les entretiens."
                incident.decision = "SANCTION"
                incident.save(update_fields=["rapport_enquete", "decision"])
                try:
                    incident.creer_sanction(
                        int(etape[1]), "Sanction décidée par le Bureau (démonstration).",
                        duree_mois=2 if etape == "S2" else None, acteur=admin)
                except Exception:
                    pass

    # ----- référentiels : propositions « Autre » des consultants -----
    def _propositions(self, consultants):
        if CatalogProposal.objects.exists() or not consultants:
            return
        lignes = (
            ("EXPERTISE", "Évaluation des risques de catastrophes", "Analyse des aléas naturels pour les projets d'infrastructure."),
            ("EXPERTISE", "Économie circulaire", "Réemploi et valorisation des déchets dans les chaînes de production."),
            ("SECTEUR", "Pêche et aquaculture", "Exploitation des ressources halieutiques."),
            ("LANGUE", "Soninké", ""),
            ("GEOGRAPHIE", "Delta intérieur du Niger", "Zone humide du centre du pays."),
        )
        for k, (type_terme, libelle, definition) in enumerate(lignes):
            CatalogProposal.objects.create(
                type_terme=type_terme, libelle_propose=libelle, definition_proposee=definition,
                justification="Aucune entrée existante ne décrit mon domaine d'intervention.",
                propose_par=consultants[k % len(consultants)])
