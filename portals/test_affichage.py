"""Préférence d'affichage liste/carte sur les pages de contenus du membre."""
import pytest
from django.urls import reverse

pytestmark = pytest.mark.django_db

PAGES = [
    ("resources_list", "ressources"),
    ("article_list", "articles"),
    ("opportunities_list", "opportunites"),
]


@pytest.mark.parametrize("nom,section", PAGES)
def test_page_propose_le_choix_liste_carte(client, membre_actif, nom, section):
    client.force_login(membre_actif)
    page = client.get(reverse(nom)).content.decode()
    assert "data-affichage-conteneur" in page
    assert 'data-affichage-choix="carte"' in page and 'data-affichage-choix="liste"' in page
    assert "data-affichage-global" in page
    assert f'var section = "{section}"' in page
