"""Lot 21 : accès de gestion séparé de l'identité, trois rôles, gestion du groupe journalisée, seed."""
import pytest
from django.core.management import call_command
from django.urls import reverse

from accounts.models import AccesGestion, User
from amee.access import has_area_access, role_gestion
from audit.models import AuditEvent
from backoffice.seed_adresses import GROUPE_GESTION, MEMBRES_BUREAU

pytestmark = pytest.mark.django_db


def _user(email, role="CONSULTANT", **kw):
    return User.objects.create_user(email=email, password="mdp-de-test-123", role=role, **kw)


@pytest.fixture
def admin(db):
    return _user("admin@test.ml", "SUPERADMIN")


def test_un_consultant_du_groupe_garde_son_identite_et_entre_dans_la_gestion(client):
    u = _user("c@test.ml")
    AccesGestion.objects.create(user=u, role="COMPTA")
    assert u.role == "CONSULTANT" and role_gestion(u) == "COMPTA"
    assert has_area_access(u, "tresorerie") and not has_area_access(u, "parametres")
    client.force_login(u)
    assert client.get(reverse("bo_dashboard")).status_code == 200


def test_un_consultant_ordinaire_ne_voit_jamais_la_gestion(client):
    u = _user("simple@test.ml")
    assert role_gestion(u) is None and not has_area_access(u, "tableau_de_bord")
    client.force_login(u)
    assert client.get(reverse("bo_dashboard")).status_code == 403


def test_un_acces_retire_n_est_pas_recree_par_un_enregistrement(client):
    u = _user("b@test.ml", "BUREAU")
    assert role_gestion(u) == "BUREAU"
    AccesGestion.objects.filter(user=u).update(actif=False)
    u.save()
    assert role_gestion(u) is None


def test_la_page_du_groupe_est_reservee_au_superadmin(client):
    bureau = _user("bu@test.ml", "BUREAU")
    client.force_login(bureau)
    assert client.get(reverse("bo_groupe_gestion")).status_code == 403


def test_le_superadmin_ajoute_change_et_retire_avec_journal(client, admin):
    cible = _user("nouveau@test.ml")
    client.force_login(admin)
    page = client.get(reverse("bo_groupe_gestion"))
    assert page.status_code == 200 and "Décide des adhésions" in page.content.decode()

    client.post(reverse("bo_groupe_gestion_ajouter"), {"email": "nouveau@test.ml", "role": "BUREAU"})
    acces = AccesGestion.objects.get(user=cible)
    assert acces.role == "BUREAU" and cible.role == "CONSULTANT"

    client.post(reverse("bo_groupe_gestion_modifier", args=[acces.pk]), {"action": "role", "role": "COMPTA"})
    acces.refresh_from_db()
    assert acces.role == "COMPTA"

    client.post(reverse("bo_groupe_gestion_modifier", args=[acces.pk]), {"action": "retirer"})
    acces.refresh_from_db()
    assert not acces.actif and role_gestion(cible) is None

    client.post(reverse("bo_groupe_gestion_modifier", args=[acces.pk]), {"action": "retablir"})
    acces.refresh_from_db()
    assert acces.actif
    actions = list(AuditEvent.objects.filter(domaine="GESTION").order_by("pk").values_list("action", flat=True))
    assert actions == ["acces_accorde", "role_change", "acces_retire", "acces_retabli"]
    assert AuditEvent.objects.filter(action="role_change").get().details == {"role_avant": "BUREAU"}


def test_on_ne_modifie_ni_soi_meme_ni_le_dernier_superadmin(client, admin):
    autre_admin = _user("a2@test.ml", "SUPERADMIN")
    client.force_login(admin)
    moi = AccesGestion.objects.get(user=admin)
    client.post(reverse("bo_groupe_gestion_modifier", args=[moi.pk]), {"action": "retirer"})
    moi.refresh_from_db()
    assert moi.actif
    # un seul SUPERADMIN restant : l'autre ne peut pas être rétrogradé par un tiers
    AccesGestion.objects.filter(user=admin).update(role="BUREAU")
    client.force_login(autre_admin)
    client.post(reverse("bo_groupe_gestion_modifier", args=[AccesGestion.objects.get(user=autre_admin).pk]),
                {"action": "role", "role": "BUREAU"})
    assert AccesGestion.objects.get(user=autre_admin).role == "SUPERADMIN"


def test_ajouter_exige_un_compte_existant(client, admin):
    client.force_login(admin)
    client.post(reverse("bo_groupe_gestion_ajouter"), {"email": "inconnu@test.ml", "role": "BUREAU"})
    assert not AccesGestion.objects.filter(user__email="inconnu@test.ml").exists()


def test_seed_groupe_gestion(settings, mailoutbox):
    settings.DEBUG = True
    call_command("seed_groupe_gestion")
    call_command("seed_groupe_gestion")  # sans doublon
    roles = sorted(AccesGestion.objects.values_list("role", flat=True))
    assert roles == ["BUREAU", "BUREAU", "COMPTA", "SUPERADMIN"]
    assert AccesGestion.objects.get(user__email="mdmaiga01@gmail.com").role == "SUPERADMIN"
    assert not mailoutbox
    assert all(not User.objects.get(email=e).has_usable_password() for e, _ in GROUPE_GESTION)
    assert AuditEvent.objects.filter(domaine="GESTION").count() == 4


def test_les_adresses_des_seeds_viennent_d_une_seule_constante():
    emails = {e for _, e, _ in MEMBRES_BUREAU}
    from backoffice.management.commands import seed_board_membership, seed_members_be
    assert {e for e, _ in seed_board_membership.MAPPING} == emails
    assert {e for _, e in seed_members_be.MEMBRES} == emails


def test_migration_des_comptes_actuels():
    """Les rôles de gestion, les superutilisateurs et les sièges du mandat en cours deviennent des accès."""
    import importlib
    from datetime import date

    from django.apps import apps

    from cms.models import BoardMembership, BoardRole, Mandat
    from memberships.models import Membership

    migration = importlib.import_module("accounts.migrations.0010_acces_gestion_comptes_actuels")
    ancien = _user("ancien@test.ml", "COMPTA")
    siege = _user("siege@test.ml")
    Membership.objects.create(user=siege, statut="VALIDE", date_expiration=date(2099, 1, 1))
    mandat = Mandat.objects.create(nom="M", date_debut=date(2024, 1, 1), date_fin=date(2026, 12, 31), actif=True)
    BoardMembership.objects.create(membership=siege.membership, mandat=mandat, role=BoardRole.objects.create(titre="S"))
    simple = _user("simple2@test.ml")
    AccesGestion.objects.all().delete()
    migration.creer_acces(apps, None)
    assert role_gestion(ancien) == "COMPTA" and role_gestion(siege) == "BUREAU" and role_gestion(simple) is None


def test_actions_groupees_retirer_retablir_changer_le_role(client, admin):
    a, b = _user("l1@test.ml"), _user("l2@test.ml")
    AccesGestion.objects.create(user=a, role="BUREAU")
    AccesGestion.objects.create(user=b, role="BUREAU")
    ids = list(AccesGestion.objects.filter(user__in=[a, b]).values_list("pk", flat=True))
    client.force_login(admin)
    url = reverse("bo_groupe_gestion_lot")
    client.post(url, {"acces": ids, "action": "retirer"})
    assert role_gestion(a) is None and role_gestion(b) is None
    client.post(url, {"acces": ids, "action": "retablir"})
    assert role_gestion(a) == "BUREAU"
    client.post(url, {"acces": ids, "action": "role", "role": "COMPTA"})
    assert role_gestion(a) == role_gestion(b) == "COMPTA"
    assert AuditEvent.objects.filter(domaine="GESTION", action="acces_retire").count() == 2


def test_action_groupee_ne_touche_ni_soi_ni_le_dernier_superadmin(client, admin):
    autre = _user("s2@test.ml", "SUPERADMIN")
    client.force_login(admin)
    tous = list(AccesGestion.objects.values_list("pk", flat=True))
    client.post(reverse("bo_groupe_gestion_lot"), {"acces": tous, "action": "retirer"})
    assert role_gestion(admin) == "SUPERADMIN" and role_gestion(autre) is None  # soi-même épargné
    client.force_login(admin)
    AccesGestion.objects.filter(user=autre).update(actif=True)
    # retirer les deux SUPERADMIN d'un coup est refusé (rien ne change)
    client.post(reverse("bo_groupe_gestion_lot"), {"acces": [AccesGestion.objects.get(user=autre).pk], "action": "role", "role": "BUREAU"})
    assert role_gestion(autre) == "BUREAU"


def test_action_groupee_exige_une_selection_et_une_action(client, admin):
    client.force_login(admin)
    client.post(reverse("bo_groupe_gestion_lot"), {"action": "retirer"})
    assert role_gestion(admin) == "SUPERADMIN"
    assert client.post(reverse("bo_groupe_gestion_lot"), {"acces": ["1"], "action": "x"}).status_code == 302


def test_un_compte_de_gestion_sans_acces_ni_espace_ne_boucle_pas(client):
    u = _user("perdu@test.ml", "BUREAU")
    AccesGestion.objects.filter(user=u).update(actif=False)
    client.force_login(u)
    page = client.get(reverse("login"))
    assert page.status_code == 200 and "Contactez l&#x27;association" in page.content.decode()
    assert "_auth_user_id" not in client.session  # déconnecté


def test_retirer_la_gestion_laisse_l_espace_membre(client):
    from datetime import date

    from memberships.models import Membership

    u = _user("garde@test.ml", "BUREAU")
    Membership.objects.create(user=u, statut="VALIDE", date_expiration=date(2099, 1, 1))
    AccesGestion.objects.filter(user=u).update(actif=False)
    client.force_login(u)
    assert client.get(reverse("bo_dashboard")).status_code == 403
    reponse = client.get(reverse("login"))
    assert reponse.status_code == 302 and reponse.url == reverse("portal_dashboard")
    assert client.get(reverse("portal_dashboard")).status_code == 200


def test_les_pages_du_bureau_sans_vocabulaire_technique(client, admin):
    client.force_login(admin)
    for nom in ("bo_courrier", "bo_parametres"):
        page = client.get(reverse(nom)).content.decode().lower()
        for mot in ("commande planifiée", "tâche planifiée", "cron", "purger_donnees", "envoyer_courrier", "au prochain passage"):
            assert mot not in page, (nom, mot)
