import hashlib
import json
import uuid

from memberships.models import Membership
from memberships.models import MembershipPeriod
from audit.services import enregistrer_evenement
from tresorerie.models import PaymentOperation, Transaction
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.db import transaction as db_transaction
from amee.mailing import login_url, salutation, send_password_setup_email, set_unknown_password
from amee.courrier import envoyer
from courrier.models import TypeCourrier

User = get_user_model()


def _valeur_canonique(valeur):
    if hasattr(valeur, "_meta") and hasattr(valeur, "pk"):
        return {"model": valeur._meta.label_lower, "pk": valeur.pk}
    if hasattr(valeur, "isoformat"):
        return valeur.isoformat()
    if isinstance(valeur, dict):
        return {str(cle): _valeur_canonique(item) for cle, item in sorted(valeur.items())}
    if isinstance(valeur, (list, tuple)):
        return [_valeur_canonique(item) for item in valeur]
    return valeur


def _empreinte_operation(acteur, lignes, metadata):
    payload = {
        "acteur_id": getattr(acteur, "pk", None),
        "lignes": _valeur_canonique(lignes),
        "metadata": _valeur_canonique(metadata),
    }
    contenu = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)
    return hashlib.sha256(contenu.encode("utf-8")).hexdigest()


def _instantane_transaction(transaction):
    operation = getattr(transaction, "operation", None)
    return {
        "id": transaction.pk,
        "statut": transaction.statut,
        "type": transaction.type_transaction,
        "categorie": transaction.categorie,
        "montant": str(transaction.montant),
        "devise": "XOF",
        "description": transaction.description,
        "date_transaction": transaction.date_transaction.isoformat() if transaction.date_transaction else None,
        "membre_id": transaction.membre_id,
        "email_payeur": transaction.email_payeur,
        "organization_id": transaction.organization_id,
        "cree_par_id": transaction.cree_par_id,
        "cree_le": transaction.cree_le.isoformat() if transaction.cree_le else None,
        "appliquee_le": transaction.appliquee_le.isoformat() if transaction.appliquee_le else None,
        "operation_id": transaction.operation_id,
        "cle_idempotence": operation.cle_idempotence if operation else None,
        "numero_ligne_operation": transaction.numero_ligne_operation,
        "transaction_reference_id": transaction.transaction_reference_id,
        "est_ajustement": transaction.est_ajustement,
    }


def _mettre_a_jour_projection_adhesion(membership):
    derniere_periode = membership.periodes.filter(statut="VALIDE").order_by("-date_fin", "-pk").first()
    if derniere_periode:
        membership.date_activation = derniere_periode.date_debut
        membership.date_expiration = derniere_periode.date_fin
    else:
        membership.date_activation = None
        membership.date_expiration = None
    membership.save(update_fields=["date_activation", "date_expiration"])


def _supprimer_transaction_verrouillee(transaction, acteur, motif):
    # Les anciennes contre-écritures liées sont retirées avec leur écriture source;
    # chaque ligne conserve son instantané propre dans l’application d’audit.
    enfants = list(transaction.ajustements.select_for_update().order_by("pk"))
    for enfant in enfants:
        _supprimer_transaction_verrouillee(enfant, acteur, motif)

    periode = MembershipPeriod.objects.select_for_update().filter(source_transaction=transaction).first()
    if periode:
        instantane_periode = {
            "id": periode.pk,
            "membership_id": periode.membership_id,
            "date_debut": periode.date_debut.isoformat(),
            "date_fin": periode.date_fin.isoformat(),
            "statut": periode.statut,
            "origine": periode.origine,
            "source_transaction_id": transaction.pk,
        }
        periode.statut = "ANNULEE"
        periode.motif_correction = motif.strip() or "Période clôturée après suppression de son écriture comptable."
        periode.save(update_fields=["statut", "motif_correction"])
        enregistrer_evenement(
            domaine="ADHESION",
            action="PERIODE_CLOTUREE_SUPPRESSION_ECRITURE",
            objet=periode,
            instantane=instantane_periode,
            acteur=acteur,
            motif=motif,
            details={"transaction_supprimee_id": transaction.pk},
        )
        membership = Membership.objects.select_for_update().get(pk=periode.membership_id)
        _mettre_a_jour_projection_adhesion(membership)

    operation_id = transaction.operation_id
    instantane = _instantane_transaction(transaction)
    event = enregistrer_evenement(
        domaine="TRESORERIE",
        action="TRANSACTION_SUPPRIMEE",
        objet=transaction,
        instantane=instantane,
        acteur=acteur,
        motif=motif,
        details={"operation_id": operation_id},
    )
    transaction.delete()

    if operation_id and not Transaction.objects.filter(operation_id=operation_id).exists():
        PaymentOperation.objects.filter(pk=operation_id).update(statut="ANNULEE")
    return event


@db_transaction.atomic
def supprimer_transaction(transaction_id, *, acteur, motif=""):
    """Supprime une écriture erronée après l’avoir copiée dans le journal d’audit."""
    transaction_obj = Transaction.objects.select_for_update().select_related(
        "operation", "membre", "organization", "cree_par"
    ).get(pk=transaction_id)
    return _supprimer_transaction_verrouillee(transaction_obj, acteur, motif)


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
        return envoyer(
            TypeCourrier.ADHESION_ENREGISTREE,
            user.email,
            "Votre adhésion est enregistrée - AMEE",
            (
                f"{salutation(user.first_name)}\n\n"
                f"Votre adhésion a été enregistrée par la trésorerie. Votre identifiant membre est "
                f"{user.id_membre_association}.\n\n"
                f"Connectez-vous avec votre mot de passe : {login_url()}\n\nL'équipe AMEE"
            ),
            utilisateur=user,
        )
    return send_password_setup_email(
        user,
        subject="Activation de votre compte membre - AMEE",
        intro=f"{salutation(user.first_name)}\n\nVotre adhésion a été enregistrée par la trésorerie de l'AMEE.",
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
            if verrouillee.operation_id and verrouillee.operation.statut != "VALIDEE":
                PaymentOperation.objects.filter(pk=verrouillee.operation_id).update(statut="VALIDEE")
            return False

        _appliquer_effets(transaction, envoyer_email=envoyer_email)

        transaction.appliquee_le = timezone.now()
        Transaction.objects.filter(pk=transaction.pk).update(appliquee_le=transaction.appliquee_le)
        if verrouillee.operation_id:
            PaymentOperation.objects.filter(pk=verrouillee.operation_id).update(statut="VALIDEE")
    return True


def valider_transaction(transaction, par=None, envoyer_email=True):
    """Passe un brouillon à « validée » et applique ses effets, en une seule opération."""
    with db_transaction.atomic():
        Transaction.objects.select_for_update().get(pk=transaction.pk)
        transaction.refresh_from_db()
        if transaction.statut != "VALIDEE":
            avant = _instantane_transaction(transaction)
            from workflow.transitions import transition_status
            transition_status(transaction, "VALIDEE", actor=par, reason="Validation comptable")
            if par is not None and not transaction.cree_par_id:
                transaction.cree_par = par
                transaction.save(update_fields=["cree_par"])
            appliquee = appliquer_transaction(transaction, envoyer_email=envoyer_email)
            enregistrer_evenement(
                domaine="TRESORERIE",
                action="TRANSACTION_VALIDEE",
                objet=transaction,
                instantane=_instantane_transaction(transaction),
                acteur=par or transaction.cree_par,
                details={"etat_avant": avant},
            )
            return appliquee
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
        if transaction.operation_id:
            PaymentOperation.objects.filter(pk=transaction.operation_id, membre__isnull=True).update(membre=user)

    # =========================
    # ADHESION MEMBRE
    # =========================
    if transaction.categorie == "ADHESION" and user:

        membership, _ = Membership.objects.get_or_create(user=user)
        User.objects.select_for_update().get(pk=user.pk)
        user.refresh_from_db()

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
            db_transaction.on_commit(lambda user_id=user.pk: envoyer_email_enrolement(User.objects.get(pk=user_id)))

        return

    # =========================
    # COTISATION MEMBRE
    # =========================
    if transaction.categorie == "COTISATION" and user:

        membership, _ = Membership.objects.get_or_create(user=user)
        membership = Membership.objects.select_for_update().get(pk=membership.pk)

        today = timezone.now().date()

        derniere_periode = MembershipPeriod.objects.select_for_update().filter(
            membership=membership,
            statut="VALIDE",
            date_fin__gte=today,
        ).order_by("-date_fin").first()
        if derniere_periode:
            base_date = derniere_periode.date_fin
            date_debut = base_date + timedelta(days=1)
        elif not MembershipPeriod.objects.filter(membership=membership).exists() and membership.date_expiration and membership.date_expiration >= today:
            base_date = membership.date_expiration
            date_debut = base_date + timedelta(days=1)
        else:
            base_date = today
            date_debut = today

        date_fin = base_date + timedelta(days=365)
        periode = MembershipPeriod(
            membership=membership,
            date_debut=date_debut,
            date_fin=date_fin,
            statut="VALIDE",
            origine="PAIEMENT",
            source_transaction=transaction,
            cree_par=transaction.cree_par,
        )
        periode.full_clean()
        periode.save()

        if membership.statut != "VALIDE":
            from workflow.transitions import transition_status
            transition_status(membership, "VALIDE", reason="Cotisation validée par transaction")

        membership.date_activation = today
        membership.date_expiration = date_fin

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
    def enregistrer_operation(user, lignes, cle_idempotence, *, metadata=None, envoyer_email=True):
        """Crée et applique atomiquement une saisie de caisse, sans rejouer une clé connue."""
        lignes = [dict(ligne) for ligne in lignes]
        if not lignes:
            raise ValueError("Une opération doit contenir au moins une ligne.")
        if not cle_idempotence or len(cle_idempotence) > 64:
            raise ValueError("Une clé d’idempotence de 1 à 64 caractères est obligatoire.")

        metadata = dict(metadata or {})
        empreinte = _empreinte_operation(user, lignes, metadata)
        membres = {getattr(ligne.get("membre"), "pk", None) for ligne in lignes}
        organisations = {getattr(ligne.get("organization"), "pk", None) for ligne in lignes}
        membres.discard(None)
        organisations.discard(None)
        if len(membres) > 1 or len(organisations) > 1 or (membres and organisations):
            raise ValueError("Les lignes d’une opération doivent concerner le même payeur.")

        with db_transaction.atomic():
            operation, creee = PaymentOperation.objects.get_or_create(
                cle_idempotence=cle_idempotence,
                defaults={
                    "empreinte_requete": empreinte,
                    "acteur": user,
                    "membre_id": next(iter(membres), None),
                    "organization_id": next(iter(organisations), None),
                    "date_reception": metadata.get("date_reception", timezone.now()),
                    "mode_paiement": metadata.get("mode_paiement", ""),
                    "reference_externe": metadata.get("reference_externe", ""),
                    "description": metadata.get("description", ""),
                },
            )
            operation = PaymentOperation.objects.select_for_update().get(pk=operation.pk)
            if not creee:
                if operation.empreinte_requete != empreinte:
                    raise ValueError("Cette clé d’idempotence a déjà été utilisée avec des données différentes.")
                transactions_existantes = list(operation.transactions.order_by("numero_ligne_operation", "pk"))
                if not transactions_existantes:
                    raise ValueError("Cette opération a été supprimée; créez une nouvelle saisie avec une nouvelle clé.")
                return operation, transactions_existantes

            transactions = []
            for numero, donnees in enumerate(lignes, start=1):
                donnees.setdefault("date_transaction", timezone.now().date())
                transaction = Transaction.objects.create(
                    **donnees,
                    cree_par=user,
                    statut="BROUILLON",
                    operation=operation,
                    numero_ligne_operation=numero,
                )
                enregistrer_evenement(
                    domaine="TRESORERIE",
                    action="TRANSACTION_CREEE",
                    objet=transaction,
                    instantane=_instantane_transaction(transaction),
                    acteur=user,
                    details={"operation_id": operation.pk, "numero_ligne": numero},
                )
                valider_transaction(transaction, par=user, envoyer_email=envoyer_email)
                transactions.append(transaction)

            operation.statut = "VALIDEE"
            operation.save(update_fields=["statut"])
            return operation, transactions

    @staticmethod
    def enregistrer_paiement(user, data, envoyer_email=True, cle_idempotence=None, metadata=None):
        cle_idempotence = cle_idempotence or uuid.uuid4().hex
        _, transactions = TresorerieService.enregistrer_operation(
            user, [data], cle_idempotence, metadata=metadata, envoyer_email=envoyer_email
        )
        return transactions[0]

    # -------------------------------------------------
    # ENROLEMENT ORGANISATION (VMP-001 SIMPLE)
    # -------------------------------------------------
    @staticmethod
    def enroller_organisation(
        user,
        organization,
        montant_enrolement,
        montant_cotisation=None,
        description="",
        cle_idempotence=None,
        metadata=None,
    ):

        # sécurité basique
        if organization.est_affilie:
            raise ValueError("Adhésion déjà payée. Utilisez plutôt la cotisation annuelle.")

        lignes = [{
            "type_transaction": "ENTREE",
            "categorie": "ENROLEMENT_ORG",
            "organization": organization,
            "montant": int(montant_enrolement),
            "description": description,
        }]
        if montant_cotisation:
            lignes.append({
                "type_transaction": "ENTREE",
                "categorie": "COTISATION_ORG",
                "organization": organization,
                "montant": int(montant_cotisation),
                "description": "Cotisation annuelle",
            })
        return TresorerieService.enregistrer_operation(
            user,
            lignes,
            cle_idempotence or uuid.uuid4().hex,
            metadata={"description": description, **(metadata or {})},
        )[0]

    @staticmethod
    def cotisation_organisation(
        user,
        organization,
        montant,
        description="",
        cle_idempotence=None,
        metadata=None,
    ):

        _, transactions = TresorerieService.enregistrer_operation(
            user,
            [{
                "type_transaction": "ENTREE",
                "categorie": "COTISATION_ORG",
                "organization": organization,
                "montant": int(montant),
                "description": description or "Cotisation annuelle",
            }],
            cle_idempotence or uuid.uuid4().hex,
            metadata={
                "description": description or "Cotisation annuelle",
                **(metadata or {}),
            },
        )
        return transactions[0]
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
