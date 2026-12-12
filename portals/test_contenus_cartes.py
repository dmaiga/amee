"""Actualités, ressources, opportunités : cartes seulement, sans compteur de lectures ni de téléchargements."""
import pytest
from django.urls import reverse

from cms.models import Article, Resource
from django.core.files.base import ContentFile

pytestmark = pytest.mark.django_db


def test_les_listes_sont_des_cartes_sans_compteur(client, membre_actif):
    from django.utils import timezone
    client.force_login(membre_actif)
    Article.objects.create(titre="Nouveau guide", slug="nouveau-guide", contenu="Texte", type="ACTUALITE",
                           publie=True, date_publication=timezone.now(), lectures=42)
    for nom in ("resources_list", "article_list", "opportunities_list"):
        page = client.get(reverse(nom)).content.decode()
        assert "data-affichage" not in page and "Appliquer à toutes" not in page, nom
        assert "lecture" not in page.lower() or "lectures" not in page, nom
    liste = client.get(reverse("article_list")).content.decode()
    assert 'class="card-item"' in liste and 'href="/portals/espace/articles/nouveau-guide/"' in liste and "42" not in liste
    detail = client.get(reverse("article_detail", args=["nouveau-guide"])).content.decode()
    assert "vue" not in detail.lower().replace("avenue", "") or "42 vue" not in detail
    assert reverse("article_list") in detail and "Retour au tableau de bord" not in detail


def test_detail_de_ressource_avant_telechargement(client, membre_actif):
    client.force_login(membre_actif)
    r = Resource(titre="Guide EIES", description="Méthode pas à pas", categorie="GUIDE", reserve_aux_membres=True, publie=True)
    r.fichier.save("guide.pdf", ContentFile(b"%PDF-1.4\n%%EOF\n"), save=False)
    r.save()
    liste = client.get(reverse("resources_list")).content.decode()
    assert reverse("resource_detail", args=[r.pk]) in liste and "téléchargement" not in liste
    detail = client.get(reverse("resource_detail", args=[r.pk])).content.decode()
    assert "Méthode pas à pas" in detail and reverse("resource_download", args=[r.pk]) in detail
    assert reverse("resources_list") in detail and "téléchargement" not in detail.lower().replace("télécharger", "")
