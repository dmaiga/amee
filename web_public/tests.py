import pytest
from django.urls import reverse

PAGES = [
    "acceuil",
    "public_gallery_list",
    "about_association",
    "board_list",
    "publications",
    "adhesion_info",
    "contact",
]


@pytest.mark.django_db
@pytest.mark.parametrize("name", PAGES)
def test_page_publique_sans_donnees(client, name):
    """Chaque page s'affiche sur une base vide (états vides compris)."""
    response = client.get(reverse(name))
    assert response.status_code == 200


@pytest.mark.django_db
@pytest.mark.parametrize("name", PAGES)
def test_page_sans_ressource_externe(client, name):
    """Le site public n'appelle aucun CDN ni service tiers."""
    html = client.get(reverse(name)).content.decode()
    for externe in ("cdn.", "googleapis", "dicebear", "cloudflare"):
        assert externe not in html


@pytest.mark.django_db
def test_coordonnees_depuis_une_seule_source(client):
    from web_public.context_processors import SITE_INFO

    html = client.get(reverse("contact")).content.decode()
    assert SITE_INFO["email"] in html
    assert SITE_INFO["phone"] in html


@pytest.mark.django_db
def test_page_adhesion_sans_tresorier(client):
    """Sans mandat actif, la page d'adhésion reste accessible."""
    response = client.get(reverse("adhesion_info"))
    assert response.status_code == 200
    assert "15" in response.content.decode()
