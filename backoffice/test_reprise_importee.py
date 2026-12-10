"""Reprise des données importées de l'ancienne base et rapport de contrôle."""
from datetime import date, datetime
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from accounts.models import User
from cms.models import Gallery
from memberships.models import Membership, MembershipPeriod
from roster.models import ConsultantProfile
from tresorerie.models import PaymentOperation, Transaction

pytestmark = pytest.mark.django_db


def _sortie(commande, *args):
    sortie = StringIO()
    call_command(commande, *args, stdout=sortie)
    return sortie.getvalue()


def _ancien_etat():
    """Des lignes telles que l'import les laisse: valeurs nouvelles vides, ancien rôle CLIENT."""
    ancien = User.objects.create_user(email="ancien@test.ml", password="x", role="CLIENT")
    User.objects.filter(pk=ancien.pk).update(email_confirme_le=None)
    membre = User.objects.create_user(email="membre@test.ml", password="x", role="MEMBER")
    adhesion = Membership.objects.create(user=membre, eligibilite_option="OPTION1")
    Membership.objects.filter(pk=adhesion.pk).update(
        statut="VALIDE", date_activation=date(2026, 1, 1), date_expiration=date(2027, 1, 1),
    )
    MembershipPeriod.objects.filter(membership=adhesion).delete()
    Gallery.objects.create(title="Ancienne galerie", publie=False)
    return ancien, adhesion


def test_la_simulation_n_ecrit_rien():
    ancien, _ = _ancien_etat()
    sortie = _sortie("reprise_donnees_importees")
    assert "Simulation terminée" in sortie and "1 comptes de rôle ancien" in sortie
    ancien.refresh_from_db()
    assert ancien.role == "CLIENT" and ancien.email_confirme_le is None
    assert not Gallery.objects.filter(publie=True).exists()


def test_la_reprise_remet_les_donnees_a_niveau_et_est_idempotente():
    ancien, adhesion = _ancien_etat()
    _sortie("reprise_donnees_importees", "--appliquer")
    ancien.refresh_from_db()
    assert ancien.role == "POURVOYEUR" and ancien.email_confirme_le is not None
    assert Gallery.objects.filter(publie=True).count() == 1
    assert MembershipPeriod.objects.filter(membership=adhesion, origine="REPRISE").count() == 1
    seconde = _sortie("reprise_donnees_importees", "--appliquer")
    assert all(ligne.startswith("0 ") for ligne in seconde.splitlines() if ligne[:1].isdigit())
    assert MembershipPeriod.objects.filter(membership=adhesion).count() == 1


def test_la_reprise_rattache_les_transactions_sans_rejouer_leurs_effets():
    membre = User.objects.create_user(email="m@test.ml", password="x", role="MEMBER")
    ligne = Transaction.objects.create(
        type_transaction="ENTREE", categorie="COTISATION", montant=10000, statut="VALIDEE", membre=membre,
    )
    Transaction.objects.filter(pk=ligne.pk).update(operation=None, numero_ligne_operation=None)
    PaymentOperation.objects.all().delete()
    _sortie("reprise_donnees_importees", "--appliquer")
    ligne.refresh_from_db()
    assert ligne.operation.cle_idempotence == f"legacy-transaction-{ligne.pk}" and ligne.numero_ligne_operation == 1


def test_les_consultants_valides_recoivent_leur_identifiant_dans_l_ordre():
    for i, jour in enumerate((datetime(2026, 3, 1), datetime(2026, 1, 1))):
        user = User.objects.create_user(email=f"c{i}@test.ml", password="x", role="CONSULTANT")
        profil = ConsultantProfile.objects.create(user=user, titre_professionnel="T")
        ConsultantProfile.objects.filter(pk=profil.pk).update(statut="VALIDE", date_validation=timezone.make_aware(jour), id_consultant=None)
    _sortie("reprise_donnees_importees", "--appliquer")
    ids = dict(ConsultantProfile.objects.values_list("user__email", "id_consultant"))
    assert ids["c1@test.ml"] == "CON-2026-001" and ids["c0@test.ml"] == "CON-2026-002"


def test_le_rapport_signale_un_probleme_bloquant_puis_passe_au_vert():
    User.objects.create_user(email="ancien@test.ml", password="x", role="CLIENT")
    with pytest.raises(SystemExit):
        _sortie("rapport_base")
    User.objects.filter(role="CLIENT").update(role="POURVOYEUR")
    _sortie("reprise_donnees_importees", "--appliquer")  # crée aussi le profil pourvoyeur manquant
    User.objects.create_user(email="sa@test.ml", password="x", role="SUPERADMIN")
    assert "Aucun point bloquant" in _sortie("rapport_base")


def test_la_reprise_cree_un_profil_minimal_aux_pourvoyeurs_importes_sans_profil():
    from portals.models import PourvoyeurProfile

    user = User.objects.create_user(email="rh@test.ml", password="x", role="POURVOYEUR", first_name="Awa", last_name="Diallo")
    PourvoyeurProfile.objects.filter(user=user).delete()
    with pytest.raises(SystemExit):
        _sortie("rapport_base")  # bloquant tant que le profil manque
    _sortie("reprise_donnees_importees", "--appliquer")
    profil = PourvoyeurProfile.objects.get(user=user)
    assert profil.statut_onboarding == "EN_ATTENTE" and profil.nom_entreprise == "Awa Diallo"
    _sortie("reprise_donnees_importees", "--appliquer")  # idempotente
    assert PourvoyeurProfile.objects.filter(user=user).count() == 1


def test_le_rapport_signale_les_comptes_aux_adresses_de_depart_sans_les_nommer():
    User.objects.create_user(email="sa2@test.ml", password="x", role="SUPERADMIN")
    User.objects.create_user(email="sm.diakite@amee.com", password="x", role="MEMBER")
    sortie = _sortie("rapport_base")
    assert "1 compte(s) en @amee.com" in sortie
    assert "diakite" not in sortie  # aucune donnée personnelle dans le rapport
