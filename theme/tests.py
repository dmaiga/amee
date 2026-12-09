"""Composants de l'interface: rendu commun des formulaires, garde-fous de la charte, page de revue."""
import importlib
from pathlib import Path

import pytest
from django import forms
from django.test import override_settings
from django.urls import reverse

from accounts.models import User
from theme.forms_demo import FormulaireDemo

RACINE = Path(__file__).resolve().parent.parent
MODULES_DE_FORMULAIRES = (
    "web_public.forms", "messagerie.forms", "tickets.forms", "missions.forms", "roster.forms",
    "backoffice.forms", "quality_control.forms", "portals.forms", "cms.forms", "memberships.forms",
    "tresorerie.forms", "theme.forms_demo",
)


# ---------- Rendu commun d'un formulaire ----------

def test_un_champ_a_son_libelle_son_aide_et_sa_marque_obligatoire():
    html = FormulaireDemo().as_div()
    assert '<label for="id_nom" class="amee-champ-libelle">Nom complet' in html
    assert "(obligatoire)" in html and 'aria-hidden="true"> *' in html
    assert 'id="id_nom_helptext"' in html and "apparaîtra dans l" in html
    # un champ facultatif ne porte aucune marque
    bloc_presentation = html.split('for="id_presentation"')[1].split("</label>")[0]
    assert "obligatoire" not in bloc_presentation


def test_les_erreurs_s_affichent_sous_le_champ_avec_une_alerte():
    formulaire = FormulaireDemo({"nom": "", "courriel": "pas-une-adresse", "secteur": ""})
    html = formulaire.as_div()
    assert html.count('role="alert"') >= 2
    assert "amee-champ-erreur" in html
    assert 'aria-invalid="true"' in html
    # le champ désigne le bloc qui porte son message (Django pose aria-describedby sur id_<champ>_error)
    assert 'aria-describedby="id_courriel_error"' in html and 'id="id_courriel_error"' in html
    # le message suit le champ, pas l'inverse
    assert html.index('id="id_courriel"') < html.index("Saisissez une adresse de courriel valide")


def test_la_case_a_cocher_garde_son_libelle_a_cote():
    html = FormulaireDemo().as_div()
    assert "amee-champ-case" in html
    assert html.index('id="id_visible"') < html.index('for="id_visible"')


def test_les_erreurs_generales_viennent_en_tete():
    class AvecErreurGenerale(forms.Form):
        a = forms.CharField()

        def clean(self):
            raise forms.ValidationError("Ce formulaire est incohérent.")

    html = AvecErreurGenerale({"a": "x"}).as_div()
    assert "amee-erreurs-formulaire" in html and "incohérent" in html
    assert html.index("amee-erreurs-formulaire") < html.index('id="id_a"')


def test_le_rendu_de_django_passe_par_les_gabarits_du_projet():
    from django.forms.renderers import get_default_renderer

    gabarit = get_default_renderer().get_template("django/forms/field.html")
    assert "theme/templates" in Path(gabarit.origin.name).as_posix()


# ---------- Garde-fous ----------

def _formulaires_du_projet():
    for nom in MODULES_DE_FORMULAIRES:
        module = importlib.import_module(nom)
        for objet in vars(module).values():
            if isinstance(objet, type) and issubclass(objet, forms.BaseForm) and objet.__module__ == nom:
                yield nom, objet


def test_aucun_champ_visible_n_a_un_libelle_vide():
    """Un libellé vide (`label=""`) rend un champ muet pour les lecteurs d'écran et pour tout le monde."""
    sans_libelle = []
    for nom, classe in _formulaires_du_projet():
        for champ, objet in classe.base_fields.items():
            if objet.widget.is_hidden:
                continue
            if objet.label is not None and not str(objet.label).strip():
                sans_libelle.append(f"{nom}.{classe.__name__}.{champ}")
    assert not sans_libelle, f"Champs visibles sans libellé : {sans_libelle}"


def test_le_css_compile_contient_les_composants_de_la_charte():
    """Le CSS est compilé et suivi dans git: si ce test échoue, lancer `npm --prefix theme run build`."""
    css = (RACINE / "theme/static/theme/css/app.css").read_text(encoding="utf-8")
    for classe in (".amee-section", ".amee-page-header", ".amee-item-card", ".amee-item-image", ".amee-actions",
                   ".amee-etat-vide", ".amee-champ", ".amee-champ-message", ".amee-elev-3", ".table-compact",
                   ".amee-item-media", ".amee-filtres", ".amee-filtre", ".amee-filtre-action", ".amee-item-sans-media"):
        assert classe in css, f"{classe} absent du CSS compilé"


def test_tailwind_analyse_les_gabarits_de_toutes_les_applications_des_espaces():
    """Les pages d'assistance, de messagerie et de signalement vivent hors de portals/ et backoffice/."""
    config = (RACINE / "theme/tailwind.config.cjs").read_text(encoding="utf-8")
    for dossier in ("portals", "backoffice", "tickets", "messagerie", "quality_control", "theme"):
        assert f"../{dossier}/templates/**/*.html" in config


# ---------- Page de revue ----------

@pytest.fixture
def membre_de_gestion(db):
    return User.objects.create_user(email="gestion@test.ml", password="mdp-de-test-123", role="BUREAU")


@pytest.mark.django_db
def test_la_revue_des_composants_est_introuvable_hors_developpement(client, membre_de_gestion):
    client.force_login(membre_de_gestion)
    assert client.get(reverse("theme_composants")).status_code == 404


@pytest.mark.django_db
def test_la_revue_des_composants_exige_une_connexion(client):
    with override_settings(DEBUG=True):
        assert client.get(reverse("theme_composants")).status_code == 302


@pytest.mark.django_db
def test_la_revue_des_composants_s_affiche_dans_les_deux_espaces(client, membre_de_gestion):
    client.force_login(membre_de_gestion)
    with override_settings(DEBUG=True):
        gestion = client.get(reverse("theme_composants") + "?espace=gestion")
        assert gestion.status_code == 200
        assert "backoffice/base.html" in {t.name for t in gestion.templates}
        for composant in ("amee-section", "amee-item-card", "table-compact", "amee-champ-message", "amee-etat-vide"):
            assert composant in gestion.content.decode()


# ---------- Fichiers statiques versionnés ----------

def test_l_adresse_du_css_porte_une_version_stable():
    from theme.templatetags.theme_static import static_v

    premiere = static_v("theme/css/app.css")
    assert premiere.startswith("/static/theme/css/app.css?v=") and len(premiere.split("?v=")[1]) == 10
    assert static_v("theme/css/app.css") == premiere


def test_la_version_change_quand_le_contenu_change(tmp_path):
    from theme.templatetags.theme_static import _empreinte

    fichier = tmp_path / "exemple.css"
    fichier.write_text("a{color:red}")
    avant = _empreinte(str(fichier))
    fichier.write_text("a{color:blue}")
    assert _empreinte(str(fichier)) != avant


def test_un_fichier_introuvable_garde_l_adresse_ordinaire():
    from theme.templatetags.theme_static import static_v

    assert static_v("theme/css/inexistant.css") == "/static/theme/css/inexistant.css"


@pytest.mark.django_db
def test_les_pages_des_espaces_chargent_le_css_versionne(client, membre_de_gestion):
    client.force_login(membre_de_gestion)
    page = client.get(reverse("bo_dashboard")).content.decode()
    assert "/static/theme/css/app.css?v=" in page


# ---------- Lot 17 : cartes et barre de filtres ----------

def test_les_barres_de_filtres_n_ont_pas_de_champ_sans_libelle_ni_de_hauteurs_propres():
    """Chaque filtre d'en-tête passe par le composant commun : libellé relié au champ, pas de taille propre."""
    import re
    gabarits = [
        "portals/templates/membres/article/list.html", "portals/templates/membres/opportunities/list.html",
        "portals/templates/pourvoyeurs/collaborations/collaborations.html",
        "backoffice/templates/backoffice/cms/articles/articles_list.html",
        "backoffice/templates/backoffice/cms/ressources/ressources_list.html",
        "backoffice/templates/backoffice/roster/roster_list.html",
        "backoffice/templates/backoffice/tresorerie/transactions_list.html",
    ]
    for chemin in gabarits:
        html = (RACINE / chemin).read_text(encoding="utf-8")
        assert 'class="amee-filtres' in html, chemin
        for champ in re.findall(r'<(?:select|input)(?![^>]*type="hidden")[^>]*>', html.split("amee-filtres", 1)[1].split("</form>")[0]):
            assert 'id="' in champ, f"{chemin} : champ sans identifiant relié à un libellé"
            assert "select-sm" not in champ and "input-sm" not in champ, f"{chemin} : hauteur propre"


@pytest.mark.django_db
def test_la_liste_des_articles_utilise_des_cartes_a_cadre_fixe(client, membre_de_gestion):
    from cms.models import Article
    Article.objects.create(titre="Sans image", slug="sans-image", contenu="<p>Texte</p>", publie=True)
    client.force_login(membre_de_gestion)
    html = client.get(reverse("article_list")).content.decode()
    assert 'class="amee-item-media"' in html and "amee-item-media-vide" in html
    assert 'class="amee-filtres' in html


def test_toute_page_des_espaces_est_posee_dans_le_conteneur_de_page():
    """Lot 17 : plus de page dont le texte repose directement sur le fond."""
    manquants = []
    for dossier in ("portals/templates/membres", "portals/templates/pourvoyeurs", "portals/templates/candidat",
                    "backoffice/templates/backoffice"):
        for chemin in (RACINE / dossier).rglob("*.html"):
            texte = chemin.read_text(encoding="utf-8")
            if "{% block content %}" in texte and "{% extends" in texte and "amee-page" not in texte:
                manquants.append(str(chemin.relative_to(RACINE)))
    assert not manquants, f"pages sans conteneur amee-page : {manquants}"
