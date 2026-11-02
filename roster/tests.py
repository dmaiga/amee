"""Roster: identifiant consultant, revalidation, disponibilité, recommandation, page publique."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from roster.forms import ConsultantApplicationForm
from roster.models import ConsultantProfile, generer_id_consultant

PDF = b"%PDF-1.4 cv"


def _profil(membre, statut="VALIDE", **extra):
    defaults = dict(
        titre_professionnel="Spécialiste EIES", resume_public="Dix ans d'évaluations.",
        domaines_expertise="Eau, Mines", langues="Français, Anglais", annees_experience_ees=10,
        niveau_seniorite="SENIOR", experience_geographique="Mali, Sénégal",
        cv_document=SimpleUploadedFile("cv.pdf", PDF, "application/pdf"),
        date_validation=timezone.now(),
    )
    defaults.update(extra)
    return ConsultantProfile.objects.create(user=membre, statut=statut, **defaults)


def _autre_membre(membre_actif, email):
    from datetime import timedelta

    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="CONSULTANT",
                                    first_name="Aminata", last_name="SECRET")
    from memberships.models import Membership

    Membership.objects.create(user=user, statut="VALIDE",
                              date_expiration=timezone.now().date() + timedelta(days=100))
    return user


@pytest.fixture
def bureau(db):
    return User.objects.create_user(email="bureau@test.ml", password="mdp-de-test-123", role="BUREAU")


@pytest.fixture
def pourvoyeur(db):
    return User.objects.create_user(email="emploi@test.ml", password="mdp-de-test-123", role="CLIENT")


# ---------- Identifiant consultant ----------

def test_identifiant_consultant_attribue_a_la_premiere_validation(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    profil.valider(validateur=bureau)
    annee = timezone.now().year
    assert profil.id_consultant == f"CON-{annee}-001"

    profil.statut = "SOUMIS"
    profil.save()
    profil.valider(validateur=bureau)  # revalidation: le numéro ne change pas
    assert profil.id_consultant == f"CON-{annee}-001"


def test_identifiants_consultants_se_suivent(membre_actif, bureau):
    _profil(membre_actif, id_consultant=f"CON-{timezone.now().year}-004")
    assert generer_id_consultant() == f"CON-{timezone.now().year}-005"


# ---------- Règlement et revalidation ----------

def _donnees(profil, **extra):
    donnees = dict(
        titre_professionnel=profil.titre_professionnel, resume_public=profil.resume_public,
        domaines_expertise=profil.domaines_expertise, langues=profil.langues,
        annees_experience_ees=profil.annees_experience_ees, niveau_seniorite=profil.niveau_seniorite,
        statut_professionnel="", secteurs_experience="", experience_geographique=profil.experience_geographique,
        certifications="", attestations="", lien_linkedin="", accepte_reglement="on",
    )
    donnees.update(extra)
    return donnees


def test_reglement_obligatoire(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    donnees = _donnees(profil)
    donnees.pop("accepte_reglement")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert not form.is_valid() and "accepte_reglement" in form.errors


def test_profil_valide_modifie_repasse_en_validation(membre_actif):
    profil = _profil(membre_actif)
    form = ConsultantApplicationForm(_donnees(profil, titre_professionnel="Autre titre"), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "SOUMIS"
    assert form.revalidation_declenchee
    assert profil.reglement_accepte_le


def test_profil_valide_enregistre_sans_changement_reste_valide(membre_actif):
    profil = _profil(membre_actif)
    form = ConsultantApplicationForm(_donnees(profil), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert not form.revalidation_declenchee


def test_consentement_publication_n_existe_plus():
    assert "consentement_publication" not in {f.name for f in ConsultantProfile._meta.get_fields()}
    assert "consentement_publication" not in ConsultantApplicationForm.base_fields


# ---------- Disponibilité ----------

def test_disponibilite_se_change_sans_revalidation(client, membre_actif):
    profil = _profil(membre_actif)
    client.force_login(membre_actif)
    reponse = client.post(reverse("roster_disponibilite"), {"statut_professionnel": "OUVERT"})
    assert reponse.status_code == 302
    profil.refresh_from_db()
    assert profil.statut == "VALIDE"
    assert profil.statut_professionnel == "OUVERT"
    assert profil.est_disponible is False  # case décochée = indisponible, sans toucher à la validation


def test_tableau_de_bord_roster_s_affiche(client, membre_actif):
    _profil(membre_actif)
    client.force_login(membre_actif)
    reponse = client.get(reverse("roster_dashboard"))
    assert reponse.status_code == 200
    assert "Ma disponibilité" in reponse.content.decode()


# ---------- Recommandé par l'AMEE ----------

def test_bureau_recommande_un_consultant_valide(client, membre_actif, bureau):
    profil = _profil(membre_actif)
    client.force_login(bureau)
    client.post(reverse("bo_roster_recommander", args=[profil.pk]), {"recommande": "1"})
    profil.refresh_from_db()
    assert profil.recommande_amee and profil.recommande_le

    client.post(reverse("bo_roster_recommander", args=[profil.pk]), {"recommande": "0"})
    profil.refresh_from_db()
    assert not profil.recommande_amee and profil.recommande_le is None


def test_recommandation_reservee_au_bureau_et_aux_profils_valides(client, membre_actif, pourvoyeur, bureau):
    profil = _profil(membre_actif)
    client.force_login(pourvoyeur)
    assert client.post(reverse("bo_roster_recommander", args=[profil.pk]), {"recommande": "1"}).status_code == 403

    soumis = _profil(_autre_membre(membre_actif, "soumis@test.ml"), statut="SOUMIS")
    client.force_login(bureau)
    client.post(reverse("bo_roster_recommander", args=[soumis.pk]), {"recommande": "1"})
    soumis.refresh_from_db()
    assert not soumis.recommande_amee


def test_plus_de_calcul_automatique_de_la_recommandation():
    assert not hasattr(User, "est_recommande_amee")


def test_filtre_recommandes_cote_pourvoyeur(client, membre_actif, pourvoyeur):
    reco = _profil(membre_actif, recommande_amee=True)
    autre = _profil(_autre_membre(membre_actif, "autre@test.ml"))
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("client_experts"), {"filtre": "recommandes"})
    profils = list(reponse.context["object_list"])
    assert reco in profils and autre not in profils


# ---------- Page Roster publique ----------

def test_roster_public_ne_montre_ni_identite_ni_contact(client, membre_actif):
    membre_actif.first_name, membre_actif.last_name = "Fatoumata", "TRAORE-SECRET"
    membre_actif.save()
    profil = _profil(membre_actif, id_consultant="CON-2026-001", lien_linkedin="https://linkedin.com/in/secret")
    html = client.get(reverse("public_roster")).content.decode()

    assert "Spécialiste EIES" in html
    for interdit in ("Fatoumata", "TRAORE-SECRET", membre_actif.email, "CON-2026-001", "linkedin.com/in/secret"):
        assert interdit not in html
    assert reverse("public_roster_detail", args=[profil.pk]) in html


def test_roster_public_exclut_les_profils_non_publiables(client, membre_actif):
    from datetime import timedelta

    visible = _profil(membre_actif)
    _profil(_autre_membre(membre_actif, "soumis@test.ml"), statut="SOUMIS", titre_professionnel="PROFIL-SOUMIS")
    _profil(_autre_membre(membre_actif, "indispo@test.ml"), est_disponible=False, titre_professionnel="PROFIL-INDISPO")
    suspendu = _autre_membre(membre_actif, "suspendu@test.ml")
    suspendu.statut_qualite = "SUSPENDU"
    suspendu.save()
    _profil(suspendu, titre_professionnel="PROFIL-SUSPENDU")
    expire = _autre_membre(membre_actif, "expire@test.ml")
    expire.membership.date_expiration = timezone.now().date() - timedelta(days=1)
    expire.membership.save()
    _profil(expire, titre_professionnel="PROFIL-EXPIRE")

    html = client.get(reverse("public_roster")).content.decode()
    assert visible.titre_professionnel in html
    for absent in ("PROFIL-SOUMIS", "PROFIL-INDISPO", "PROFIL-SUSPENDU", "PROFIL-EXPIRE"):
        assert absent not in html


def test_roster_public_recherche_et_recommandes(client, membre_actif):
    _profil(membre_actif, titre_professionnel="Hydrogéologue", recommande_amee=True)
    _profil(_autre_membre(membre_actif, "b@test.ml"), titre_professionnel="Sociologue")
    html = client.get(reverse("public_roster"), {"q": "hydro"}).content.decode()
    assert "Hydrogéologue" in html and "Sociologue" not in html
    html = client.get(reverse("public_roster"), {"recommandes": "1"}).content.decode()
    assert "Hydrogéologue" in html and "Sociologue" not in html


def test_detail_roster_reserve_aux_comptes_connectes(client, membre_actif):
    profil = _profil(membre_actif)
    reponse = client.get(reverse("public_roster_detail", args=[profil.pk]))
    assert reponse.status_code == 302 and reponse.url.startswith("/login/")


def test_detail_roster_pour_un_pourvoyeur_sans_contact(client, membre_actif, pourvoyeur):
    membre_actif.first_name = "Fatoumata"
    membre_actif.save()
    profil = _profil(membre_actif, lien_linkedin="https://linkedin.com/in/secret", id_consultant="CON-2026-009")
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("public_roster_detail", args=[profil.pk]))
    html = reponse.content.decode()

    assert reponse.status_code == 200
    assert "Dix ans d&#x27;évaluations." in html or "Dix ans d'évaluations." in html
    for interdit in ("Fatoumata", membre_actif.email, "linkedin.com/in/secret", "CON-2026-009"):
        assert interdit not in html
    assert reverse("client_expert_detail", args=[profil.pk]) in html


def test_detail_roster_profil_non_publiable_introuvable(client, membre_actif, pourvoyeur):
    soumis = _profil(membre_actif, statut="SOUMIS")
    client.force_login(pourvoyeur)
    assert client.get(reverse("public_roster_detail", args=[soumis.pk])).status_code == 404


def test_compte_desactive_n_a_pas_acces_au_detail(client, membre_actif, pourvoyeur):
    profil = _profil(membre_actif)
    pourvoyeur.is_active_account = False
    pourvoyeur.save()
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("public_roster_detail", args=[profil.pk]))
    assert reponse.status_code == 302
