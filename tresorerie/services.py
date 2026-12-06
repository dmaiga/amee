from memberships.models import Membership
from tresorerie.models import Transaction
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.db import transaction as db_transaction
from amee.mailing import login_url, send_mail_logged, send_password_setup_email, set_unknown_password

User = get_user_model()


# =====================================================
# EMAIL
# =====================================================
def envoyer_email_enrolement(user):
    """Prévient le membre que son adhésion est enregistrée.

    Un compte créé par la trésorerie reçoit un lien pour choisir son mot de passe; un candidat
    qui s'est inscrit lui-même (email confirmé) a déjà son mot de passe. Un échec d'envoi est
    journalisé, il ne bloque pas la transaction.
    """
    if user.email_confirme_le:
        return send_mail_logged(
            "Votre adhésion est enregistrée - AMEE",
            (
                f"Bonjour {user.first_name or ''},\n\n"
                f"Votre adhésion a été enregistrée par la trésorerie. Votre identifiant membre est "
                f"{user.id_membre_association}.\n\n"
                f"Connectez-vous avec votre mot de passe : {login_url()}\n\nL'équipe AMEE"
            ),
            user.email,
        )
    return send_password_setup_email(
        user,
        subject="Bienvenue — Activation de votre compte membre",
        intro=f"Bonjour {user.first_name or ''},\n\nVotre adhésion a été enregistrée.",
    )


# =====================================================
# MEMBER ID
# =====================================================
def generate_member_id(year=None):
    year = year or timezone.now().year

    last = User.objects.filter(
        id_membre_association__startswith=f"MEM-{year}-"
    ).order_by("-id_membre_association").first()

    if not last or not last.id_membre_association:
        num = 1
    else:
        num = int(last.id_membre_association.split("-")[-1]) + 1

    return f"MEM-{year}-{num:03d}"


# =====================================================
# REGLES METIER DECLENCHEES PAR TRANSACTION
# =====================================================
def appliquer_transaction(transaction, envoyer_email=True):
    """Seul point d'entrée des effets métier d'une transaction validée.

    Appelé par le backoffice, les services et l'admin Django. Idempotent: une
    transaction déjà appliquée ne produit aucun nouvel effet. Renvoie True si les
    effets viennent d'être appliqués.
    """
    if transaction.statut != "VALIDEE":
        raise ValueError("Seule une transaction validée peut produire des effets.")

    with db_transaction.atomic():
        verrouillee = Transaction.objects.select_for_update().get(pk=transaction.pk)
        if verrouillee.appliquee_le:
            transaction.appliquee_le = verrouillee.appliquee_le
            return False

        _appliquer_effets(transaction, envoyer_email=envoyer_email)

        transaction.appliquee_le = timezone.now()
        Transaction.objects.filter(pk=transaction.pk).update(appliquee_le=transaction.appliquee_le)
    return True


def valider_transaction(transaction, par=None, envoyer_email=True):
    """Passe un brouillon à « validée » et applique ses effets, en une seule opération."""
    with db_transaction.atomic():
        if transaction.statut != "VALIDEE":
            from workflow.transitions import transition_status
            transition_status(transaction, "VALIDEE", actor=par, reason="Validation comptable")
            if par is not None and not transaction.cree_par_id:
                transaction.cree_par = par
                transaction.save(update_fields=["cree_par"])
        return appliquer_transaction(transaction, envoyer_email=envoyer_email)


def _appliquer_effets(transaction, envoyer_email=True):

    if transaction.type_transaction != "ENTREE":
        return

    user = transaction.membre

    # création auto membre via email payeur
    if not user and transaction.email_payeur:
        user, _ = User.objects.get_or_create(
            email=transaction.email_payeur,
            defaults={"role": "MEMBER"}
        )
        transaction.membre = user
        transaction.save(update_fields=["membre"])

    # =========================
    # ADHESION MEMBRE
    # =========================
    if transaction.categorie == "ADHESION" and user:

        membership, _ = Membership.objects.get_or_create(user=user)

        is_new = False

        if not user.id_membre_association:
            user.id_membre_association = generate_member_id()
            is_new = True

        if is_new and not user.email_confirme_le:
            # Compte créé par la trésorerie: mot de passe inconnu, remplacé via le lien envoyé.
            set_unknown_password(user)

        user.role = "MEMBER"
        user.save()

        if is_new and envoyer_email:
            envoyer_email_enrolement(user)

        return

    # =========================
    # COTISATION MEMBRE
    # =========================
    if transaction.categorie == "COTISATION" and user:

        membership, _ = Membership.objects.get_or_create(user=user)

        today = timezone.now().date()

        base_date = (
            membership.date_expiration
            if membership.date_expiration and membership.date_expiration > today
            else today
        )

        membership.date_activation = today
        membership.date_expiration = base_date + timedelta(days=365)

        if membership.statut != "VALIDE":
            from workflow.transitions import transition_status
            transition_status(membership, "VALIDE", reason="Cotisation validée par transaction")

        membership.save(
            update_fields=[
                "date_activation",
                "date_expiration",
                "statut"
            ]
        )

        return

    # =========================
    # ENROLEMENT ORGANISATION
    # =========================
    if transaction.categorie == "ENROLEMENT_ORG":

        organization = transaction.organization
        if not organization:
            return

        organization.est_affilie = True
        organization.date_affiliation = timezone.now().date()
        organization.save(
            update_fields=["est_affilie", "date_affiliation"]
        )

        return
    # =========================
    # COTISATION ORGANISATION
    # =========================
    if transaction.categorie == "COTISATION_ORG":

        organization = transaction.organization
        if not organization:
            return

        today = timezone.now().date()

        # renouvellement intelligent
        if organization.date_expiration and organization.date_expiration > today:
            base_date = organization.date_expiration
        else:
            base_date = today

        organization.date_activation = today
        organization.date_expiration = base_date + timedelta(days=365)

        organization.est_affilie = True

        organization.save(
            update_fields=[
                "date_activation",
                "date_expiration",
                "est_affilie",
            ]
        )

        return

# =====================================================
# SERVICE TRESORERIE
# =====================================================
class TresorerieService:

    @staticmethod
    def enregistrer_paiement(user, data, envoyer_email=True):

        data.setdefault(
            "date_transaction",
            timezone.now().date()
        )

        transaction = Transaction.objects.create(
            **data,
            cree_par=user,
            statut="BROUILLON",
        )

        valider_transaction(transaction, envoyer_email=envoyer_email)

        return transaction

    # -------------------------------------------------
    # ENROLEMENT ORGANISATION (VMP-001 SIMPLE)
    # -------------------------------------------------
    @staticmethod
    def enroller_organisation(
        user,
        organization,
        montant_enrolement,
        montant_cotisation=None,
        description=""
    ):

        # sécurité basique
        if organization.est_affilie:
            raise ValueError("Adhésion déjà payée. Utilisez plutôt la cotisation annuelle.")

        with db_transaction.atomic():

            # 1️⃣ enrôlement
            t1 = Transaction.objects.create(
                type_transaction="ENTREE",
                categorie="ENROLEMENT_ORG",
                organization=organization,
                montant=int(montant_enrolement),
                description=description,
                statut="VALIDEE",
                cree_par=user,
            )

            appliquer_transaction(t1)

            # 2️⃣ cotisation optionnelle
            if montant_cotisation:
                t2 = Transaction.objects.create(
                    type_transaction="ENTREE",
                    categorie="COTISATION_ORG",
                    organization=organization,
                    montant=int(montant_cotisation),
                    description="Cotisation annuelle",
                    statut="VALIDEE",
                    cree_par=user,
                )

                appliquer_transaction(t2)

    @staticmethod
    def cotisation_organisation(
        user,
        organization,
        montant,
        description=""
    ):

        from .services import appliquer_transaction

        t = Transaction.objects.create(
            type_transaction="ENTREE",
            categorie="COTISATION_ORG",
            organization=organization,
            montant=int(montant),
            description=description or "Cotisation annuelle",
            statut="VALIDEE",
            cree_par=user,
        )

        appliquer_transaction(t)

        return t
    # -------------------------------------------------
    # SOLDE GLOBAL
    # -------------------------------------------------
    @staticmethod
    def get_solde():

        entrees = (
            Transaction.objects.filter(
                type_transaction="ENTREE",
                statut="VALIDEE"
            ).aggregate(total=Sum("montant"))["total"] or 0
        )

        sorties = (
            Transaction.objects.filter(
                type_transaction="SORTIE",
                statut="VALIDEE"
            ).aggregate(total=Sum("montant"))["total"] or 0
        )

        return entrees - sorties
