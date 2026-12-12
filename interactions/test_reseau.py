"""Réseau de contacts: demandes consultant ↔ consultant et blocage d'un utilisateur."""
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from interactions import services
from interactions.models import Blocage, DemandeContact
from interactions.services import DemandeImpossible
from memberships.models import Membership
from portals.models import PourvoyeurProfile
from roster.models import ConsultantProfile
from courrier.testing import vider_la_file

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4 cv"


def _consultant(email, prenom="Aminata", nom="KONATE", publier=False, titre="Spécialiste EIES"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="CONSULTANT",
                                    first_name=prenom, last_name=nom)
    Membership.objects.create(user=user, statut="VALIDE", date_expiration=timezone.now().date() + timedelta(days=100))
    profil = ConsultantProfile.objects.create(
        user=user, statut="VALIDE", titre_professionnel=titre, resume_public="Résumé.",
        domaines_expertise="Eau",
        cv_document=SimpleUploadedFile("e.pdf", PDF, "application/pdf"), date_validation=timezone.now(),
    )
    return user, profil


def _pourvoyeur(email="rh@entreprise.ml"):
    user = User.objects.create_user(email=email, password="mdp-de-test-123", role="POURVOYEUR")
    PourvoyeurProfile.objects.create(user=user, email_pro=email, nom_entreprise="Entreprise SA", secteur_activite="Mines",
                                 nom_contact="Awa", telephone_pro="1", est_verifie=True, statut_onboarding="VALIDE")
    return user


@pytest.fixture
def a(db):
    return _consultant("a@test.ml", "Awa", "TRAORE")


@pytest.fixture
def b(db):
    return _consultant("b@test.ml", "Boubacar", "DIALLO", titre="Hydrogéologue")


# ---------- Service ----------

def test_un_consultant_peut_solliciter_un_autre_consultant(a, b):
    demande = services.creer_demande(a[0], b[0], message="Bonjour")
    assert demande.statut == "EN_ATTENTE" and demande.mission is None
    services.repondre(demande, accepte=True)
    demande.refresh_from_db()
    assert demande.statut == "ACCEPTEE"
    # aucune coordonnée n'est ouverte entre consultants: l'accès contact reste réservé aux pourvoyeurs
    assert not services.pourvoyeur_a_acces(a[0], b[0])


def test_les_deux_sens_sont_possibles_mais_pas_en_double(a, b):
    services.creer_demande(a[0], b[0])
    with pytest.raises(DemandeImpossible, match="déjà écrit|déjà en relation"):
        services.creer_demande(b[0], a[0])


def test_pas_de_demande_a_soi_meme(a):
    with pytest.raises(DemandeImpossible, match="vous-même"):
        services.creer_demande(a[0], a[0])


def test_un_consultant_non_valide_ne_peut_pas_solliciter(a, b):
    ConsultantProfile.objects.filter(pk=a[1].pk).update(statut="SOUMIS")
    with pytest.raises(DemandeImpossible, match="validés"):
        services.creer_demande(User.objects.get(pk=a[0].pk), b[0])


def test_plafond_de_demandes_en_attente_vient_des_parametres_du_site(a):
    from web_public.models import ParametresAssociation

    assert services.plafond_demandes_en_attente() == 20  # valeur par défaut
    parametres = ParametresAssociation.charger()
    parametres.max_demandes_contact_en_attente = 2
    parametres.save()
    for i in range(2):
        cible, _ = _consultant(f"c{i}@test.ml", titre=f"Titre {i}")
        services.creer_demande(a[0], cible)
    derniere, _ = _consultant("derniere@test.ml")
    with pytest.raises(DemandeImpossible, match="2 demandes en attente"):
        services.creer_demande(a[0], derniere)


def test_le_sens_pourvoyeur_vers_consultant_continue_de_fonctionner(a):
    rh = _pourvoyeur()
    demande = services.creer_demande(rh, a[0], message="Besoin")
    services.repondre(demande, accepte=True)
    assert services.pourvoyeur_a_acces(rh, a[0])


# ---------- Blocage ----------

def test_bloquer_ferme_les_demandes_et_interdit_les_nouvelles(a, b):
    demande = services.creer_demande(a[0], b[0])
    services.bloquer(b[0], a[0])
    demande.refresh_from_db()
    assert demande.statut == "REFUSEE"
    for demandeur, cible in ((a[0], b[0]), (b[0], a[0])):
        with pytest.raises(DemandeImpossible, match="pas joignable"):
            services.creer_demande(demandeur, cible)


def test_bloquer_retire_l_acces_accorde_a_un_pourvoyeur(a):
    rh = _pourvoyeur()
    services.repondre(services.creer_demande(rh, a[0]), accepte=True)
    services.bloquer(a[0], rh)
    assert not services.pourvoyeur_a_acces(rh, a[0])


def test_debloquer_rend_la_possibilite_de_demander(a, b):
    services.bloquer(a[0], b[0])
    assert services.debloquer(a[0], b[0])
    assert services.creer_demande(a[0], b[0]).statut == "EN_ATTENTE"


def test_blocage_idempotent_et_pas_de_soi_meme(a, b):
    services.bloquer(a[0], b[0]); services.bloquer(a[0], b[0])
    assert Blocage.objects.count() == 1
    with pytest.raises(DemandeImpossible):
        services.bloquer(a[0], a[0])


def test_le_bureau_ne_peut_pas_etre_bloque(a):
    bureau = User.objects.create_user(email="bureau@test.ml", password="mdp-de-test-123", role="BUREAU")
    with pytest.raises(DemandeImpossible):
        services.bloquer(a[0], bureau)


# ---------- Écrans ----------

def test_reseau_nomme_les_profils_visibles_et_exclut_prives_soi_et_bloques(client, a, b):
    c, _ = _consultant("c@test.ml", "Cheick", "SIDIBE", publier=True, titre="Ingénieur public")
    d, _ = _consultant("d@test.ml", "Djeneba", "COULIBALY", titre="Bloquée")
    services.bloquer(a[0], d)
    User.objects.filter(pk=b[0].pk).update(profil_prive=True)
    client.force_login(a[0])
    page = client.get(reverse("reseau_consultants")).content.decode()
    assert "Cheick SIDIBE" in page                       # profil visible : nommé
    assert "Boubacar" not in page and "DIALLO" not in page  # profil privé : absent
    assert "Hydrogéologue" not in page
    assert "Spécialiste EIES" not in page and "Bloquée" not in page  # soi-même et bloqués absents de la liste


def test_reseau_refuse_un_pourvoyeur_et_un_consultant_non_valide(client, a):
    rh = _pourvoyeur()
    client.force_login(rh)
    assert client.get(reverse("reseau_consultants")).status_code == 302
    client.logout()
    ConsultantProfile.objects.filter(pk=a[1].pk).update(statut="SOUMIS")
    client.force_login(a[0])
    assert client.get(reverse("reseau_consultants")).status_code == 302


def test_parcours_demande_acceptation_entre_consultants(client, a, b, mailoutbox):
    client.force_login(a[0])
    client.post(reverse("reseau_demander", args=[b[1].pk]), {"message": "Bonjour"})
    assert DemandeContact.objects.get().statut == "EN_ATTENTE"
    vider_la_file()
    assert len(mailoutbox) == 1 and "Aminata" not in mailoutbox[0].body and "TRAORE" not in mailoutbox[0].body

    client.force_login(b[0])
    page = client.get(reverse("mises_en_contact")).content.decode()
    assert "Awa" not in page and "TRAORE" not in page      # demandeur anonyme avant acceptation
    demande = DemandeContact.objects.get()
    client.post(reverse("mise_en_contact_repondre", args=[demande.pk]), {"action": "accepter"})
    demande.refresh_from_db()
    assert demande.statut == "ACCEPTEE"
    assert "Awa TRAORE" in client.get(reverse("mises_en_contact")).content.decode()


def test_bloquer_depuis_les_ecrans_et_liste_des_bloques(client, a, b):
    client.force_login(a[0])
    client.post(reverse("bloquer_utilisateur", args=[b[0].pk]), {"retour": "reseau"})
    assert Blocage.objects.filter(bloqueur=a[0], bloque=b[0]).exists()
    page = client.get(reverse("bloques_membre")).content.decode()
    assert "Hydrogéologue" in page and "Boubacar" not in page
    client.post(reverse("debloquer_utilisateur", args=[b[0].pk]))
    assert not Blocage.objects.exists()


def test_le_pourvoyeur_ne_voit_plus_un_consultant_qui_l_a_bloque(client, a):
    rh = _pourvoyeur()
    client.force_login(rh)
    assert client.get(reverse("pourvoyeur_expert_detail", args=[a[1].pk])).status_code == 200
    services.bloquer(a[0], rh)
    assert client.get(reverse("pourvoyeur_expert_detail", args=[a[1].pk])).status_code == 404
    assert a[1].titre_professionnel not in client.get(reverse("pourvoyeur_experts")).content.decode()


def test_retour_de_redirection_limite_aux_pages_connues(client, a, b):
    client.force_login(a[0])
    reponse = client.post(reverse("bloquer_utilisateur", args=[b[0].pk]), {"retour": "https://evil.example"})
    assert reponse.status_code == 302 and "evil" not in reponse["Location"]
