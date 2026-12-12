"""Le seed de démonstration tourne sans erreur, sans e-mail, et sans doublon à la deuxième exécution."""
import pytest
from django.core.management import call_command

from accounts.models import User
from interactions.models import ContactRequest, DemandeContact
from messagerie.models import Message
from missions.models import Mission, MissionApplication
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db


def test_seed_demo_est_complet_et_relancable(settings, mailoutbox):
    settings.DEBUG = True
    call_command("seed_demo", verbosity=0)
    comptes = User.objects.count()
    missions = Mission.objects.count()
    assert ConsultantProfile.objects.filter(user__email__endswith="@demo.example.test").count() == 24
    assert User.objects.filter(profil_prive=True).count() == 3
    assert missions >= 20 and MissionApplication.objects.exists() and ContactRequest.objects.exists()
    assert DemandeContact.objects.exists() and Message.objects.filter(lu_le__isnull=True).exists()
    from tresorerie.models import Transaction
    assert Transaction.objects.filter(description__startswith="[Démo]").count() >= 10  # paiements enregistrés
    assert not mailoutbox
    call_command("seed_demo", verbosity=0)
    assert User.objects.count() == comptes and Mission.objects.count() == missions


def test_seed_demo_refuse_hors_developpement(settings):
    settings.DEBUG = False
    from django.core.management.base import CommandError
    with pytest.raises(CommandError):
        call_command("seed_demo", verbosity=0)
