"""Ressources avec documents joints : formulaire du Bureau, accès aux fichiers, commande d'import du colloque."""

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.urls import reverse

from accounts.models import User
from cms.models import Resource, ResourceDocument

PDF = b"%PDF-1.4\n%%EOF\n"


def _pdf(nom):
    return SimpleUploadedFile(nom, PDF, content_type="application/pdf")


def _donnees_formulaire(**extra):
    return {"titre_fr": "Programme", "categorie": "AUTRE", "publie": "on", "fichier": _pdf("principal.pdf"),
            "documents-TOTAL_FORMS": "2", "documents-INITIAL_FORMS": "0",
            "documents-MIN_NUM_FORMS": "0", "documents-MAX_NUM_FORMS": "1000", **extra}


@pytest.mark.django_db
def test_le_bureau_joint_plusieurs_documents_a_une_ressource(client):
    client.force_login(User.objects.create_user(email="bureau@test.ml", password="x-123456", role="BUREAU"))
    reponse = client.post(reverse("bo_ressource_create"), _donnees_formulaire(**{
        "documents-0-titre": "Jour 1", "documents-0-fichier": _pdf("j1.pdf"),
        "documents-1-titre": "Jour 2", "documents-1-fichier": _pdf("j2.pdf"),
    }))
    assert reponse.status_code == 302
    ressource = Resource.objects.get()
    assert list(ressource.documents.values_list("titre", flat=True)) == ["Jour 1", "Jour 2"]


@pytest.mark.django_db
def test_un_document_refuse_bloque_l_enregistrement(client):
    client.force_login(User.objects.create_user(email="bureau@test.ml", password="x-123456", role="BUREAU"))
    reponse = client.post(reverse("bo_ressource_create"), _donnees_formulaire(**{
        "documents-0-titre": "Piégé", "documents-0-fichier": SimpleUploadedFile("virus.exe", b"MZ"),
    }))
    assert reponse.status_code == 200
    assert not Resource.objects.exists()


@pytest.mark.django_db
def test_les_documents_suivent_l_acces_de_la_ressource(client):
    reservee = Resource.objects.create(titre_fr="Réservée", categorie="AUTRE", fichier=_pdf("a.pdf"), reserve_aux_membres=True)
    libre = Resource.objects.create(titre_fr="Libre", categorie="AUTRE", fichier=_pdf("b.pdf"), reserve_aux_membres=False)
    doc_reserve = ResourceDocument.objects.create(ressource=reservee, titre="Annexe", fichier=_pdf("c.pdf"))
    doc_libre = ResourceDocument.objects.create(ressource=libre, titre="Annexe", fichier=_pdf("d.pdf"))
    assert client.get(doc_libre.fichier.url).status_code == 200            # public : ouvert à tous
    assert client.get(doc_reserve.fichier.url).status_code in (302, 403)   # réservé : connexion exigée
    reponse = client.get(reverse("pub_ressource_detail", args=[libre.pk]))
    assert "Annexe" in reponse.content.decode()


NOMS = ["PROGRAMME_SCIENTIFIQUE_DETAILLE.pdf", "JOUR_1 15_decembre_Grande_salle.pdf",
        "JOUR_2_16_decembre_Petite_salle_1.pdf", "JOUR_3_17_decembre_Petite_salle_2.pdf", "autre_chose.pdf"]


@pytest.mark.django_db
def test_import_du_colloque_cree_une_seule_ressource_et_ses_documents(tmp_path):
    for nom in NOMS:
        (tmp_path / nom).write_bytes(PDF)
    call_command("importer_ressources_colloque", dossier=str(tmp_path))
    ressource = Resource.objects.get()
    assert not ressource.reserve_aux_membres and ressource.publie
    assert "Hôtel du Millénium" in ressource.description_fr
    assert list(ressource.documents.values_list("titre", flat=True)) == [
        "Jour 1 (mardi 15 décembre) – Grande salle",
        "Jour 2 (mercredi 16 décembre) – Petite salle 1",
        "Jour 3 (jeudi 17 décembre) – Petite salle 2"]
    call_command("importer_ressources_colloque", dossier=str(tmp_path))      # relance : rien en double
    assert Resource.objects.count() == 1 and ressource.documents.count() == 3


@pytest.mark.django_db
def test_import_sans_le_programme_principal_echoue(tmp_path):
    (tmp_path / NOMS[1]).write_bytes(PDF)
    with pytest.raises(Exception, match="PROGRAMME_SCIENTIFIQUE_DETAILLE"):
        call_command("importer_ressources_colloque", dossier=str(tmp_path))


@pytest.mark.django_db
def test_page_publique_liste_tous_les_documents_et_le_partage_a_droite(client):
    ressource = Resource.objects.create(titre_fr="Programme", categorie="AUTRE", fichier=_pdf("a.pdf"), reserve_aux_membres=False)
    ResourceDocument.objects.create(ressource=ressource, titre="Jour 1", fichier=_pdf("b.pdf"))
    html = client.get(reverse("pub_ressource_detail", args=[ressource.pk])).content.decode()
    assert "Documents à télécharger" in html and "Jour 1" in html and "Programme" in html
    assert "Partager" in html and "Copier le lien" in html
    assert "card--featured" not in html


@pytest.mark.django_db
def test_page_publique_a_un_bouton_qui_mene_aux_documents(client):
    ressource = Resource.objects.create(titre_fr="Programme", categorie="AUTRE", fichier=_pdf("a.pdf"), reserve_aux_membres=False)
    ResourceDocument.objects.create(ressource=ressource, titre="Jour 1", fichier=_pdf("b.pdf"))
    html = client.get(reverse("pub_ressource_detail", args=[ressource.pk])).content.decode()
    assert 'href="#documents-ressource"' in html and "Télécharger les documents (2)" in html

