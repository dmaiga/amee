"""Visibilité des missions: publique par défaut, privée partagée nommément."""
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from interactions import services as contacts
from memberships.models import Membership
from missions import services
from missions.forms import MissionCreateForm
from missions.models import Mission, MissionPartage
from portals.models import Notification, PourvoyeurProfile
from roster.models import ConsultantProfile

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4 cv"


def _consultant(email, nom="KONATE"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="CONSULTANT",
                                    first_name="Aminata", last_name=nom)
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    ConsultantProfile.objects.create(
        user=user, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_document=SimpleUploadedFile("e.pdf", PDF, "application/pdf"), date_validation=timezone.now())
    return user


def _pourvoyeur(email="rh@entreprise.ml"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=email, nom_entreprise="Entreprise SA", secteur_activite="Mines",
                                     nom_contact="Awa", telephone_pro="1", est_verifie=True, statut_onboarding="VALIDE")
    return user


def _mission(pourvoyeur, type_publication="PUBLIQUE", **extra):
    return Mission.objects.create(
        pourvoyeur=pourvoyeur, titre="Audit eau", description="d", domaine="Eau", statut="ACTIVE",
        type_publication=type_publication, publie_le=timezone.now(), **extra)


def _en_relation(pourvoyeur, consultant):
    contacts.repondre(contacts.creer_demande(pourvoyeur, consultant), accepte=True)


@pytest.fixture
def rh(db):
    return _pourvoyeur()


@pytest.fixture
def amie(db):
    return _consultant("amie@test.ml", "AMIE")


@pytest.fixture
def autre(db):
    return _consultant("autre@test.ml", "AUTRE")


# ---------- Règles ----------

def test_une_mission_est_publique_par_defaut(rh):
    assert Mission(pourvoyeur=rh).type_publication == "PUBLIQUE"
    form = MissionCreateForm(pourvoyeur=rh)
    assert form["type_publication"].value() == "PUBLIQUE"


def test_mission_privee_visible_seulement_des_consultants_designes(rh, amie, autre):
    _en_relation(rh, amie)
    privee = _mission(rh, "PRIVEE")
    publique = _mission(rh, "PUBLIQUE", date_fin=timezone.now().date() + timedelta(days=5))
    services.partager(privee, [amie])
    assert set(Mission.objects.visibles_pour(amie)) == {privee, publique}
    assert set(Mission.objects.visibles_pour(autre)) == {publique}


def test_mission_privee_expiree_ou_close_n_est_plus_visible(rh, amie):
    _en_relation(rh, amie)
    privee = _mission(rh, "PRIVEE", date_fin=timezone.now().date() - timedelta(days=1))
    services.partager(privee, [amie])
    assert not Mission.objects.visibles_pour(amie).exists()


def test_on_ne_designe_que_des_consultants_en_relation(rh, amie, autre):
    _en_relation(rh, amie)
    assert list(services.consultants_partageables(rh)) == [amie]
    privee = _mission(rh, "PRIVEE")
    with pytest.raises(services.PartageImpossible, match="déjà en relation"):
        services.partager(privee, [autre])
    assert not MissionPartage.objects.exists()


def test_une_mission_publique_ne_se_partage_pas_nommement(rh, amie):
    _en_relation(rh, amie)
    with pytest.raises(services.PartageImpossible, match="appel à mission privé"):
        services.partager(_mission(rh, "PUBLIQUE"), [amie])


def test_un_consultant_qui_retire_son_acces_n_est_plus_proposable(rh, amie):
    _en_relation(rh, amie)
    contacts.retirer_acces(rh.demandes_contact_envoyees.get())
    assert list(services.consultants_partageables(rh)) == []


# ---------- Écrans ----------

def test_creation_privee_partage_et_ne_notifie_pas_tous_les_consultants(client, rh, amie, autre):
    _en_relation(rh, amie)
    client.force_login(rh)
    reponse = client.post(reverse("pourvoyeur_mission_create"), {
        "titre": "Mission secrète", "description": "d", "domaine": "Eau", "type_publication": "PRIVEE",
        "consultants_designes": [amie.pk], "devise": "XOF",
    })
    assert reponse.status_code == 302, getattr(reponse, "context", None) and reponse.context["form"].errors
    mission = Mission.objects.get()
    assert [p.consultant for p in mission.partages.all()] == [amie]
    assert Notification.objects.filter(user=amie, type="MISSION_PRIVEE").count() == 1
    assert not Notification.objects.filter(user=autre).exists()


def test_creation_publique_notifie_les_consultants_valides(client, rh, amie, autre):
    client.force_login(rh)
    client.post(reverse("pourvoyeur_mission_create"), {
        "titre": "Mission ouverte", "description": "d", "domaine": "Eau", "type_publication": "PUBLIQUE",
        "date_fin": (timezone.now().date() + timedelta(days=10)).isoformat(), "devise": "XOF",
    })
    assert Notification.objects.filter(type="MISSION_PUBLIQUE").count() == 2


def test_le_formulaire_refuse_un_consultant_hors_reseau(client, rh, amie):
    client.force_login(rh)
    reponse = client.post(reverse("pourvoyeur_mission_create"), {
        "titre": "M", "description": "d", "domaine": "Eau", "type_publication": "PRIVEE",
        "consultants_designes": [amie.pk], "devise": "XOF",
    })
    assert reponse.status_code == 200 and "consultants_designes" in reponse.context["form"].errors
    assert not Mission.objects.exists()


def test_consultant_voit_et_ouvre_la_mission_privee_partagee_seulement(client, rh, amie, autre):
    _en_relation(rh, amie)
    privee = _mission(rh, "PRIVEE")
    services.partager(privee, [amie])
    url = reverse("consultant_mission_detail", args=[privee.pk])
    client.force_login(amie)
    assert client.get(url).status_code == 200
    assert "Réservé à vous" in client.get(reverse("consultant_mission_list")).content.decode()
    client.force_login(autre)
    assert client.get(url).status_code == 404
    assert privee.titre not in client.get(reverse("consultant_mission_list")).content.decode()


def test_gestion_du_partage_depuis_la_fiche_mission(client, rh, amie):
    _en_relation(rh, amie)
    privee = _mission(rh, "PRIVEE")
    client.force_login(rh)
    client.post(reverse("mission_partager", args=[privee.pk]), {"consultants": [amie.pk]})
    assert privee.partages.count() == 1
    assert amie.get_full_name() in client.get(reverse("pourvoyeur_mission_detail", args=[privee.pk])).content.decode()
    client.post(reverse("mission_retirer_partage", args=[privee.pk, amie.pk]))
    assert privee.partages.count() == 0


def test_un_autre_pourvoyeur_ne_gere_pas_le_partage(client, rh, amie):
    _en_relation(rh, amie)
    privee = _mission(rh, "PRIVEE")
    intrus = _pourvoyeur("intrus@entreprise.ml")
    client.force_login(intrus)
    assert client.post(reverse("mission_partager", args=[privee.pk]), {"consultants": [amie.pk]}).status_code == 404
    assert not privee.partages.exists()


def test_migration_ciblee_vers_privee():
    import importlib
    from django.apps import apps

    migration = importlib.import_module("missions.migrations.0007_alter_mission_type_publication_missionpartage")
    rh = _pourvoyeur()
    mission = _mission(rh, "PRIVEE")
    Mission.objects.filter(pk=mission.pk).update(type_publication="CIBLEE")
    migration.ciblee_vers_privee(apps, None)
    mission.refresh_from_db()
    assert mission.type_publication == "PRIVEE"
