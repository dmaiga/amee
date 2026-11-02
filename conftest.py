# conftest.py
import pytest
from datetime import date
from django.contrib.auth import get_user_model
from tresorerie.models import Transaction
from tresorerie.services import appliquer_transaction

User = get_user_model()


@pytest.fixture(autouse=True)
def stockages_temporaires(settings, tmp_path):
    """Aucun test n'écrit dans media/ ni dans private_media/."""
    settings.MEDIA_ROOT = tmp_path / "media"
    settings.PRIVATE_MEDIA_ROOT = tmp_path / "private_media"


# -----------------------------
# MEMBRE ACTIF (piloté trésorerie)
# -----------------------------
@pytest.fixture
def membre_actif(db):

    email = "member@test.com"

    # ADHESION (événement comptable)
    adhesion = Transaction.objects.create(
        type_transaction="ENTREE",
        categorie="ADHESION",
        email_payeur=email,
        montant=5000,
        date_transaction=date.today(),
        statut="BROUILLON",
    )

    adhesion.statut = "VALIDEE"
    adhesion.save()
    appliquer_transaction(adhesion)

    user = adhesion.membre

    # COTISATION (événement comptable)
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

    user.refresh_from_db()
    return user
