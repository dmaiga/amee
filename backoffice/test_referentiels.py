"""Écran « Référentiels du roster » : accès, versionnage, saisies en « Autre »."""

import pytest
from django.urls import reverse

from accounts.models import User
from audit.models import AuditEvent
from roster.models import (
    CatalogProposal, Certification, ConsultantCertification, ConsultantProfile, Expertise,
    ProfileDataHistory, SecteurActivite, ZoneGeographique,
)


def _connecter(client, role):
    user = User.objects.create_user(email=f"{role.lower()}@test.ml", password="test-123", role=role)
    client.force_login(user)
    return user


@pytest.mark.django_db
@pytest.mark.parametrize("role,attendu", [("BUREAU", 200), ("SUPERADMIN", 200), ("COMPTA", 403), ("CONSULTANT", 403)])
def test_acces_a_l_ecran(client, role, attendu):
    _connecter(client, role)
    assert client.get(reverse("bo_referentiels")).status_code == attendu
    assert client.get(reverse("bo_referentiel_nouveau", args=["domaines"])).status_code == attendu


@pytest.mark.django_db
def test_un_consultant_ordinaire_ne_peut_rien_ecrire(client):
    _connecter(client, "CONSULTANT")
    reponse = client.post(reverse("bo_referentiel_nouveau", args=["domaines"]), {"libelle": "Pirate", "motif": "x"})
    assert reponse.status_code == 403
    assert not Expertise.objects.filter(libelle="Pirate").exists()


@pytest.mark.django_db
@pytest.mark.parametrize("famille", ["domaines", "secteurs", "zones", "langues", "certifications", "autres"])
def test_chaque_onglet_s_affiche(client, famille):
    _connecter(client, "BUREAU")
    assert client.get(reverse("bo_referentiels"), {"famille": famille}).status_code == 200


@pytest.mark.django_db
def test_ajout_d_un_terme_avec_trace(client):
    acteur = _connecter(client, "BUREAU")
    reponse = client.post(reverse("bo_referentiel_nouveau", args=["certifications"]), {
        "libelle": "Audit énergétique", "organisme": "AFNOR", "ordre": 5, "est_actif": "on", "motif": "Demande du Bureau",
    })
    assert reponse.status_code == 302
    terme = Certification.objects.get(libelle="Audit énergétique")
    assert terme.code == "audit_energetique" and terme.version == 1
    assert ProfileDataHistory.objects.filter(evenement="CREATION_CATALOGUE", object_id=terme.pk, acteur=acteur).exists()
    assert AuditEvent.objects.filter(domaine="ROSTER", action="referentiel_cree", objet_id=str(terme.pk)).exists()


@pytest.mark.django_db
def test_versionnage_et_desactivation(client):
    _connecter(client, "SUPERADMIN")
    terme = Expertise.objects.create(code="eau2", libelle="Hydro", ordre=1)
    url = reverse("bo_referentiel_modifier", args=["domaines", terme.pk])
    base = {"libelle": "Hydro", "ordre": 1, "est_actif": "on", "motif": "Aucun changement"}

    client.post(url, base)
    terme.refresh_from_db()
    assert terme.version == 1  # rien de versionné n'a changé

    client.post(url, {**base, "libelle": "Hydrologie appliquée", "motif": "Précision"})
    terme.refresh_from_db()
    assert (terme.libelle, terme.version) == ("Hydrologie appliquée", 2)

    client.post(url, {"libelle": "Hydrologie appliquée", "ordre": 1, "motif": "Doublon"})  # case décochée
    terme.refresh_from_db()
    assert terme.est_actif is False and terme.version == 3
    assert ProfileDataHistory.objects.filter(evenement="MODIFICATION_CATALOGUE", object_id=terme.pk).count() == 3


@pytest.mark.django_db
def test_motif_obligatoire_et_doublon_refuse(client):
    _connecter(client, "BUREAU")
    Expertise.objects.create(code="eau3", libelle="Eau")
    url = reverse("bo_referentiel_nouveau", args=["domaines"])
    assert client.post(url, {"libelle": "Nouveau", "ordre": 0, "est_actif": "on"}).status_code == 200
    reponse = client.post(url, {"libelle": " eau ", "ordre": 0, "est_actif": "on", "motif": "x"})
    assert reponse.status_code == 200 and Expertise.objects.filter(libelle__iexact="eau").count() == 1


@pytest.mark.django_db
def test_le_code_ne_change_pas_et_rien_ne_se_supprime(client):
    _connecter(client, "BUREAU")
    terme = Expertise.objects.create(code="stable", libelle="Stable")
    url = reverse("bo_referentiel_modifier", args=["domaines", terme.pk])
    client.post(url, {"code": "autre-code", "libelle": "Stable", "ordre": 0, "est_actif": "on", "motif": "x"})
    terme.refresh_from_db()
    assert terme.code == "stable"
    assert "supprimer" not in client.get(url).content.decode().lower()


@pytest.mark.django_db
def test_famille_inconnue_donne_404(client):
    _connecter(client, "BUREAU")
    assert client.get(reverse("bo_referentiels"), {"famille": "nimporte"}).status_code == 404


def _profil(email, **champs):
    user = User.objects.create_user(email=email, password="test-123", role="CONSULTANT")
    return ConsultantProfile.objects.create(user=user, statut="SOUMIS", **champs)


@pytest.mark.django_db
def test_saisies_en_autre_regroupees_par_texte_identique(client):
    _connecter(client, "BUREAU")
    _profil("a@test.ml", secteurs_autres="Pêche\nTourisme", zones_autres="Kayes")
    _profil("b@test.ml", secteurs_autres="  pêche ", domaines_autres="Hydrologie")
    p3 = _profil("c@test.ml")
    ConsultantCertification.objects.create(profil=p3, intitule="Permis drone", organisme="ASECNA")
    ConsultantCertification.objects.create(profil=_profil("d@test.ml"), intitule="permis DRONE")

    saisies = client.get(reverse("bo_referentiels"), {"famille": "autres"}).context["saisies"]
    index = {(s["famille"], s["libelle"].casefold()): s for s in saisies}
    assert index[("secteurs", "pêche")]["nombre_profils"] == 2
    assert index[("secteurs", "tourisme")]["nombre_profils"] == 1
    assert index[("domaines", "hydrologie")]["nombre_profils"] == 1
    assert index[("certifications", "permis drone")]["nombre_profils"] == 2
    assert index[("certifications", "permis drone")]["organisme"] == "ASECNA"


@pytest.mark.django_db
def test_creer_le_terme_depuis_une_saisie_et_clore_la_proposition(client):
    acteur = _connecter(client, "BUREAU")
    profil = _profil("a@test.ml", secteurs_autres="Pêche")
    CatalogProposal.objects.create(
        type_terme="SECTEUR", libelle_propose="pêche", propose_par=profil.user, statut="A_EXAMINER",
    )
    reponse = client.post(reverse("bo_referentiel_creer_autre"), {"famille": "secteurs", "libelle": "Pêche"})
    assert reponse.status_code == 302
    terme = SecteurActivite.objects.get(libelle="Pêche")
    assert terme.est_actif and terme.code == "peche"
    proposition = CatalogProposal.objects.get()
    assert proposition.statut == "ACCEPTEE" and proposition.cible == terme and proposition.examine_par == acteur
    assert AuditEvent.objects.filter(action="referentiel_cree", objet_id=str(terme.pk)).exists()

    saisies = client.get(reverse("bo_referentiels"), {"famille": "autres"}).context["saisies"]
    assert [s["deja_dans_la_liste"] for s in saisies] == [True]

    # Un second clic ne crée pas de doublon.
    client.post(reverse("bo_referentiel_creer_autre"), {"famille": "secteurs", "libelle": "pêche"})
    assert SecteurActivite.objects.filter(libelle__iexact="pêche").count() == 1


@pytest.mark.django_db
def test_creer_une_zone_et_une_certification_depuis_une_saisie(client):
    _connecter(client, "BUREAU")
    client.post(reverse("bo_referentiel_creer_autre"), {"famille": "zones", "libelle": "Kayes"})
    client.post(reverse("bo_referentiel_creer_autre"), {"famille": "certifications", "libelle": "Permis drone", "organisme": "ASECNA"})
    assert ZoneGeographique.objects.get(libelle="Kayes").type_zone == "ZONE"
    assert Certification.objects.get(libelle="Permis drone").organisme == "ASECNA"


@pytest.mark.django_db
def test_creer_depuis_autre_refuse_aux_non_habilites(client):
    _connecter(client, "COMPTA")
    reponse = client.post(reverse("bo_referentiel_creer_autre"), {"famille": "secteurs", "libelle": "Pêche"})
    assert reponse.status_code == 403
    assert not SecteurActivite.objects.filter(libelle="Pêche").exists()
