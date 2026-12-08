"""Remet à niveau les données importées depuis l'ancienne base (MariaDB) après `scripts/import_legacy_mariadb.py`.

Pourquoi: l'import se fait dans une base déjà migrée, donc les migrations de données (qui ne portaient
que sur des lignes déjà là) n'ont rien trouvé à traiter. Cette commande rejoue leur effet sur les
lignes importées, avec le schéma actuel:

- comptes: adresse considérée comme confirmée (date d'inscription), rôle ancien `CLIENT` -> `POURVOYEUR`;
- galeries: celles de l'ancien site restent publiées (seulement si aucune galerie n'est publiée encore);
- adhésions valides: période de cotisation « reprise » à partir des dates existantes;
- transactions: chacune est rattachée à une opération de caisse (`legacy-transaction-<id>`);
- consultants validés: identifiant `CON-AAAA-NNN` dans l'ordre de validation;
- profils pourvoyeur: secteur d'activité rattaché au catalogue; profil minimal « en attente » pour les comptes
  pourvoyeur importés sans profil (l'ancienne base n'en avait pas), à compléter par la personne puis à valider par le Bureau.

Sans option: simulation (compte ce qui serait fait). `--appliquer` écrit. Idempotente, sauf pour les
galeries: à lancer **une fois, juste après l'import**. Les identifiants membres (`MEM-AAAA-NNN`) relèvent
de `corriger_ids_membres` et de `seed_members_be`, pas de cette commande.
"""
import hashlib

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F


class Command(BaseCommand):
    help = "Rejoue sur les données importées l'effet des migrations de données (simulation par défaut)."

    def add_arguments(self, parser):
        parser.add_argument("--appliquer", action="store_true", help="Écrit les changements (sinon simulation).")

    def handle(self, *args, appliquer=False, **options):
        etapes = (
            ("comptes à confirmer", self.confirmer_comptes),
            ("comptes de rôle ancien « client »", self.client_vers_pourvoyeur),
            ("galeries de l'ancien site à publier", self.publier_galeries),
            ("périodes d'adhésion à reprendre", self.reprendre_periodes),
            ("transactions à rattacher à une opération", self.rattacher_transactions),
            ("consultants validés sans identifiant", self.identifiants_consultants),
            ("secteurs de pourvoyeur à rattacher", self.secteurs_pourvoyeurs),
            ("comptes pourvoyeur sans profil", self.profils_pourvoyeurs_manquants),
        )
        with transaction.atomic():
            for libelle, etape in etapes:
                n = etape(appliquer)
                self.stdout.write(f"{n} {libelle}")
            if not appliquer:
                transaction.set_rollback(True)
        self.stdout.write(self.style.SUCCESS("Reprise terminée." if appliquer else "Simulation terminée (rien n'a été écrit)."))

    # --- étapes (chacune renvoie le nombre de lignes concernées) -------------------------------

    def confirmer_comptes(self, appliquer):
        from accounts.models import User

        qs = User.objects.filter(email_confirme_le__isnull=True)
        n = qs.count()
        if appliquer:
            qs.update(email_confirme_le=F("date_joined"))
        return n

    def client_vers_pourvoyeur(self, appliquer):
        from accounts.models import User
        from interactions.models import ContactRequest

        comptes = User.objects.filter(role="CLIENT")
        contacts = ContactRequest.objects.filter(initie_par="CLIENT")
        n = comptes.count() + contacts.count()
        if appliquer:
            comptes.update(role="POURVOYEUR")
            contacts.update(initie_par="POURVOYEUR")
        return n

    def publier_galeries(self, appliquer):
        from cms.models import Gallery

        if Gallery.objects.filter(publie=True).exists():
            return 0
        n = Gallery.objects.count()
        if appliquer:
            Gallery.objects.update(publie=True)
        return n

    def reprendre_periodes(self, appliquer):
        from memberships.models import Membership, MembershipPeriod

        n = 0
        adhesions = Membership.objects.filter(
            statut="VALIDE", date_activation__isnull=False, date_expiration__isnull=False,
        )
        for adhesion in adhesions:
            if adhesion.date_expiration < adhesion.date_activation:
                continue  # ligne incohérente: elle garde le repli historique
            if MembershipPeriod.objects.filter(membership=adhesion).exists():
                continue
            n += 1
            if appliquer:
                MembershipPeriod.objects.create(
                    membership=adhesion, origine="REPRISE", statut="VALIDE",
                    date_debut=adhesion.date_activation, date_fin=adhesion.date_expiration,
                )
        return n

    def rattacher_transactions(self, appliquer):
        from tresorerie.models import PaymentOperation, Transaction

        n = 0
        for ligne in Transaction.objects.filter(operation__isnull=True).order_by("pk"):
            n += 1
            if not appliquer:
                continue
            cle = f"legacy-transaction-{ligne.pk}"
            operation, _ = PaymentOperation.objects.get_or_create(
                cle_idempotence=cle,
                defaults={
                    "empreinte_requete": hashlib.sha256(cle.encode("utf-8")).hexdigest(),
                    "statut": ligne.statut if ligne.statut in {"BROUILLON", "VALIDEE", "ANNULEE"} else "BROUILLON",
                    "acteur_id": ligne.cree_par_id,
                    "membre_id": ligne.membre_id,
                    "organization_id": ligne.organization_id,
                    "date_reception": ligne.cree_le,
                    "description": f"Reprise de la transaction #{ligne.pk}; groupement historique inconnu.",
                },
            )
            # update(): pas de save(), donc aucun effet de bord (adhésion, écritures) rejoué.
            Transaction.objects.filter(pk=ligne.pk).update(operation_id=operation.pk, numero_ligne_operation=1)
        return n

    def identifiants_consultants(self, appliquer):
        from roster.models import ConsultantProfile

        profils = ConsultantProfile.objects.filter(statut="VALIDE", id_consultant__isnull=True).order_by("date_validation", "pk")
        n, compteurs = 0, {}
        for profil in profils:
            n += 1
            if not appliquer:
                continue
            annee = (profil.date_validation or profil.cree_le).year
            if annee not in compteurs:
                dernier = (
                    ConsultantProfile.objects.filter(id_consultant__startswith=f"CON-{annee}-")
                    .order_by("-id_consultant").first()
                )
                compteurs[annee] = int(dernier.id_consultant.split("-")[-1]) if dernier else 0
            compteurs[annee] += 1
            ConsultantProfile.objects.filter(pk=profil.pk).update(id_consultant=f"CON-{annee}-{compteurs[annee]:03d}")
        return n

    def secteurs_pourvoyeurs(self, appliquer):
        from portals.models import PourvoyeurProfile, SecteurActivitePourvoyeur

        profils = PourvoyeurProfile.objects.filter(secteur_activite_catalogue__isnull=True).exclude(secteur_activite="")
        n = 0
        for profil in profils:
            libelle = (profil.secteur_activite or "").strip()
            if not libelle:
                continue
            n += 1
            if appliquer:
                terme = SecteurActivitePourvoyeur.objects.filter(libelle__iexact=libelle).first()
                if terme is None:
                    ordre = (SecteurActivitePourvoyeur.objects.order_by("-ordre").values_list("ordre", flat=True).first() or 0) + 1
                    terme = SecteurActivitePourvoyeur.objects.create(libelle=libelle, ordre=ordre)
                PourvoyeurProfile.objects.filter(pk=profil.pk).update(secteur_activite_catalogue=terme)
        return n

    def profils_pourvoyeurs_manquants(self, appliquer):
        from accounts.models import User
        from portals.models import PourvoyeurProfile

        n = 0
        for user in User.objects.filter(role="POURVOYEUR", pourvoyeur_profile__isnull=True):
            n += 1
            if appliquer:
                nom = user.get_full_name() or user.email
                PourvoyeurProfile.objects.create(
                    user=user, statut_onboarding="EN_ATTENTE", nom_entreprise=nom, email_pro=user.email, nom_contact=nom,
                )
        return n
