#tresorerie/tests.py
import pytest
from datetime import date
from django.contrib.auth import get_user_model
from tresorerie.models import Transaction
from tresorerie.services import appliquer_transaction, valider_transaction

User = get_user_model()


@pytest.mark.django_db
def test_adhesion_creates_member():

    t = Transaction.objects.create(
        type_transaction="ENTREE",
        categorie="ADHESION",
        email_payeur="expert@test.com",
        montant=5000,
        date_transaction=date.today(),
        statut="BROUILLON",
    )

    # validation comptable réelle
    t.statut = "VALIDEE"
    t.save()
    appliquer_transaction(t)

    user = t.membre
    user.refresh_from_db() 
    assert user is not None
    assert user.id_membre_association is not None


@pytest.mark.django_db
def test_cotisation_before_adhesion():

    user = User.objects.create_user(
        email="reverse@test.com",
        password="x"
    )

    # COTISATION d'abord
    cotisation = Transaction.objects.create(
        type_transaction="ENTREE",
        categorie="COTISATION",
        membre=user,
        montant=10000,
        date_transaction=date.today(),
        statut="BROUILLON",
    )

    cotisation.statut = "VALIDEE"
    cotisation.save()
    appliquer_transaction(cotisation)

    # ADHESION ensuite
    adhesion = Transaction.objects.create(
        type_transaction="ENTREE",
        categorie="ADHESION",
        email_payeur=user.email,
        montant=5000,
        date_transaction=date.today(),
        statut="BROUILLON",
    )

    adhesion.statut = "VALIDEE"
    adhesion.save()
    appliquer_transaction(adhesion)

    user.refresh_from_db()

    assert user.membership.est_actif is True


@pytest.mark.django_db
def test_cotisation_conserve_la_periode_et_met_a_jour_les_dates_projection():
    from memberships.models import MembershipPeriod

    user = User.objects.create_user(email="cotisation@test.com", password="x", role="MEMBER")
    cotisation = Transaction.objects.create(
        type_transaction="ENTREE",
        categorie="COTISATION",
        membre=user,
        montant=10000,
        date_transaction=date.today(),
        statut="BROUILLON",
    )

    valider_transaction(cotisation, envoyer_email=False)

    user.refresh_from_db()
    membership = user.membership
    periode = MembershipPeriod.objects.get(source_transaction=cotisation)
    assert membership.date_activation == periode.date_debut
    assert membership.date_expiration == periode.date_fin
    assert membership.est_membre_actif
