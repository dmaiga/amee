# conftest.py
import pytest
from datetime import date
from django.contrib.auth import get_user_model
from tresorerie.models import Transaction
from tresorerie.services import valider_transaction

User = get_user_model()


@pytest.fixture(autouse=True)
def hachage_rapide_pour_les_tests(settings):
    """Tests seulement : un hachage de mot de passe instantané (le vrai coûte environ 0,4 s par compte créé, ce qui
    représente plusieurs minutes sur toute la suite). La production garde le hachage de sécurité de Django."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture(autouse=True)
def sans_delai_antiabus(settings):
    """Les tests envoient leurs formulaires immédiatement; un test dédié vérifie le délai minimal."""
    settings.ANTIABUS_DELAI_MINIMAL = 0


@pytest.fixture(autouse=True)
def reglement_valide_pour_les_tests(settings):
    """Les parcours roster utilisent le règlement validé par l'AMEE."""
    settings.ROSTER_REGLEMENT_APPROUVE = True


@pytest.fixture(autouse=True)
def sans_conversion_video(settings):
    """Les tests ne lancent jamais ffmpeg : la conversion est testée à part, avec un faux ffmpeg."""
    settings.VIDEO_TRAITEMENT = False
    settings.VIDEO_TRAITEMENT_AUTO = False


@pytest.fixture(autouse=True)
def miniatures_sur_linstant(settings):
    """Pas de fil d'arrière-plan en test : les miniatures se préparent tout de suite, de façon prévisible."""
    settings.MINIATURES_ARRIERE_PLAN = False


@pytest.fixture
def antiabus():
    """Champs anti-abus valides, comme ceux d'un formulaire affiché dans un navigateur."""
    from amee import antiabus as module

    return {"antiabus_jeton": module.jeton_formulaire()}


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

    valider_transaction(adhesion, envoyer_email=False)
    adhesion.refresh_from_db()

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

    valider_transaction(cotisation, envoyer_email=False)

    user.refresh_from_db()
    return user
