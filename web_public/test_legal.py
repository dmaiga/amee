"""Pages légales: couverture de la messagerie et des signalements, mention APDP honnête."""
import html

import pytest
from django.urls import reverse

from accounts.models import User
from web_public.models import ParametresAssociation

pytestmark = pytest.mark.django_db
PAGES_AVEC_APDP = ("politique_confidentialite", "conditions_utilisation", "reglement_roster")


def _texte(client, nom):
    reponse = client.get(reverse(nom))
    assert reponse.status_code == 200
    return html.unescape(reponse.content.decode())


def test_la_politique_couvre_la_messagerie_et_les_fichiers(client):
    page = _texte(client, "politique_confidentialite")
    for attendu in (
        "Messagerie interne : vos messages et fichiers",
        "Uniquement les deux participants",
        "ne sont pas chiffrés de bout en bout",
        "5 Mo par envoi",
        "métadonnées",
        "espace privé",
        "lecture seule",
        "La suppression d'un compte supprime les conversations",
    ):
        assert attendu in page, attendu


def test_la_politique_couvre_signalements_tickets_et_appareil(client):
    page = _texte(client, "politique_confidentialite")
    for attendu in (
        "Signalements, incidents et sanctions",
        "ni le contenu ni l'auteur",
        "consignée avec son auteur et sa date",
        "Tickets d'assistance",
        "préférence d'affichage",
        "Évolution de cette politique",
    ):
        assert attendu in page, attendu


def test_les_conditions_d_utilisation_couvrent_les_nouveaux_services(client):
    page = _texte(client, "conditions_utilisation")
    for attendu in ("Messagerie interne", "Assistance auprès du Bureau", "Signalements, sanctions et comptes restreints",
                    "bloquer un utilisateur", "5 Mo par envoi"):
        assert attendu in page, attendu


def test_la_conformite_n_est_pas_annoncee(client):
    for nom in PAGES_AVEC_APDP:
        page = _texte(client, nom).lower()
        assert "entièrement conforme" not in page and "certifié" not in page and "garantit la conformité" not in page


def test_sans_reference_la_demarche_apdp_est_dite_en_cours(client):
    for nom in PAGES_AVEC_APDP:
        page = _texte(client, nom)
        assert "en cours d'obtention" in page and "aucun numéro de récépissé APDP n'est encore affiché" in page


def test_la_reference_apdp_saisie_remplace_la_mention_en_cours(client):
    ParametresAssociation.objects.update_or_create(pk=1, defaults={"apdp_recepisse": "N° 2026/0042/APDP"})
    for nom in PAGES_AVEC_APDP:
        page = _texte(client, nom)
        assert "N° 2026/0042/APDP" in page
        assert "en cours d'obtention" not in page


def test_la_reference_apdp_se_regle_au_back_office(client):
    admin = User.objects.create_user(email="admin@test.ml", password="x", role="SUPERADMIN")
    client.force_login(admin)
    page = client.get(reverse("bo_parametres")).content.decode()
    assert "apdp_recepisse" in page and "Protection des données" in page
    donnees = {
        "adresse": "Siège", "telephone": "70 00 00 00", "telephone_href": "+22370000000", "email": "a@amee-ml.com",
        "linkedin": "", "recepisse": "N° 1", "date_creation": "2016-10-12", "frais_adhesion": "5000",
        "cotisation_annuelle": "10000", "cotisation_bureau_etude": "100000", "max_demandes_contact_en_attente": "20", "delai_nouvelle_demande_jours": "30",
        "apdp_recepisse": "N° 99/APDP",
        "conservation_messages_mois": "24", "conservation_tickets_mois": "24",
        "conservation_incidents_sans_suite_mois": "12", "conservation_incidents_sanction_mois": "36",
        "conservation_notifications_mois": "12", "conservation_contacts_mois": "24",
        "conservation_courrier_jours": "30", "conservation_courrier_echec_jours": "90",
        "courrier_taille_lot": "30", "courrier_plafond_heure": "100",
    }
    assert client.post(reverse("bo_parametres"), donnees).status_code == 302
    client.logout()
    assert "N° 99/APDP" in _texte(client, "politique_confidentialite")
