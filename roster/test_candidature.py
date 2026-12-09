"""Candidature au roster refondue : un CV, « Autre » à la place des propositions, certifications communes."""
import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from roster.forms import ConsultantApplicationForm, ConsultantCertificationForm
from roster.models import (
    Certification, ConsultantCertification, ConsultantExpertise, ConsultantProfile, Expertise, ProfileDataHistory,
)

pytestmark = pytest.mark.django_db
PDF = b"%PDF-1.4 cv"


def _cv(nom="cv.pdf"):
    return SimpleUploadedFile(nom, PDF, "application/pdf")


def _donnees(**extra):
    donnees = {
        "titre_professionnel": "Spécialiste EIES", "resume_public": "Dix ans d'évaluations.",
        "niveau_seniorite": "SENIOR", "statut_professionnel": "",
        "mots_cles": ["eau"], "domaines_autres": "", "secteurs_autres": "", "zones_autres": "",
        "annees_experience_ees": "6", "diplome_principal_niveau": "MASTER",
        "diplome_principal_intitule": "Gestion de l'environnement", "diplome_principal_environnement": "on",
        "annee_diplome_principal": "2015", "lien_linkedin": "", "accepte_reglement": "on",
        "langues-TOTAL_FORMS": "1", "langues-INITIAL_FORMS": "0", "langues-MIN_NUM_FORMS": "0",
        "langues-MAX_NUM_FORMS": "1000", "langues-0-langue": "fr", "langues-0-niveau": "MAITRISE",
        "certifications-TOTAL_FORMS": "0", "certifications-INITIAL_FORMS": "0",
        "certifications-MIN_NUM_FORMS": "0", "certifications-MAX_NUM_FORMS": "1000",
    }
    donnees.update(extra)
    return donnees


@pytest.fixture
def nouveau_profil(membre_actif):
    return ConsultantProfile.objects.create(user=membre_actif)


# ---------- Un seul CV ----------

def test_le_cv_du_profil_est_le_seul_demande_et_il_est_obligatoire(nouveau_profil):
    form = ConsultantApplicationForm(_donnees(), instance=nouveau_profil)
    assert "cv_document" not in form.fields and "cv_public" in form.fields
    assert not form.is_valid() and "cv_public" in form.errors

    form = ConsultantApplicationForm(_donnees(), {"cv_public": _cv()}, instance=nouveau_profil)
    assert form.is_valid(), form.errors
    profil = form.save(nouveau_profil.user)
    assert profil.cv_public and profil.statut == "SOUMIS"


def test_un_profil_deja_valide_avec_l_ancien_cv_n_est_pas_bloque(membre_actif):
    profil = ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_document=_cv("ancien.pdf"), date_validation=timezone.now())
    form = ConsultantApplicationForm(_donnees(), instance=profil)
    assert form.fields["cv_public"].required is False


def test_le_consultant_remplace_son_cv_sans_revalidation(client, membre_actif):
    profil = ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_public=_cv("v1.pdf"), date_validation=timezone.now())
    ancien = profil.cv_public.name
    client.force_login(membre_actif)
    reponse = client.post(reverse("roster_cv"), {"cv_public": _cv("v2.pdf")})
    assert reponse.status_code == 302
    profil.refresh_from_db()
    assert profil.statut == "VALIDE" and profil.cv_public.name and profil.cv_public.name != ancien
    assert profil.profil_modifie_le is not None and profil.profil_modifie_par == membre_actif
    assert ProfileDataHistory.objects.filter(evenement="MODIFICATION_PROFIL").exists()


def test_remplacer_le_cv_sans_fichier_ne_change_rien(client, membre_actif):
    profil = ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_public=_cv("v1.pdf"), date_validation=timezone.now())
    ancien = profil.cv_public.name
    client.force_login(membre_actif)
    client.post(reverse("roster_cv"), {})
    profil.refresh_from_db()
    assert profil.cv_public.name == ancien


def test_la_carte_mon_cv_est_sur_le_tableau_de_bord_du_consultant_valide(client, membre_actif):
    ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_public=_cv(), date_validation=timezone.now())
    client.force_login(membre_actif)
    page = client.get(reverse("roster_dashboard")).content.decode()
    assert "data-mon-cv" in page and reverse("roster_cv") in page


def test_la_gestion_voit_le_cv_unique_avec_repli_sur_l_ancien(client, membre_actif):
    bureau = User.objects.create_user(email="bureau@test.ml", password="mdp-de-test-123", role="BUREAU")
    profil = ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_document=_cv("ancien.pdf"), date_validation=timezone.now())
    client.force_login(bureau)
    page = client.get(reverse("bo_roster_detail", args=[profil.pk])).content.decode()
    assert "ancien CV d&#x27;évaluation" in page or "ancien CV d'évaluation" in page
    profil.cv_public = _cv("nouveau.pdf")
    profil.save()
    page = client.get(reverse("bo_roster_detail", args=[profil.pk])).content.decode()
    assert "Voir le CV" in page and "Voir l&#x27;ancien CV" in page or "Voir l'ancien CV" in page


# ---------- « Autre » à la place des propositions ----------

def test_un_domaine_ecrit_en_autre_suffit(nouveau_profil):
    form = ConsultantApplicationForm(_donnees(mots_cles=[], domaines_autres="Hydrogéologie"), {"cv_public": _cv()}, instance=nouveau_profil)
    assert form.is_valid(), form.errors
    assert form.save(nouveau_profil.user).domaines_expertise == "Hydrogéologie"


def test_ni_domaine_ni_autre_est_refuse(nouveau_profil):
    form = ConsultantApplicationForm(_donnees(mots_cles=[]), {"cv_public": _cv()}, instance=nouveau_profil)
    assert not form.is_valid() and "mots_cles" in form.errors


def test_la_page_proposer_un_terme_renvoie_vers_la_candidature(client, membre_actif):
    client.force_login(membre_actif)
    reponse = client.get(reverse("roster_catalog_proposal"), follow=True)
    assert reponse.redirect_chain[-1][0] == reverse("roster_profile")
    assert "choisissez « Autre »" in reponse.content.decode().replace("&laquo;", "«").replace("&raquo;", "»") or "Autre" in reponse.content.decode()


def test_le_formulaire_ne_parle_plus_de_superadmin_ni_de_proposition(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    assert "superadmin" not in page.lower() and "Proposer un terme" not in page


def test_nom_de_la_langue_masque_hors_autre_dans_le_modele_de_ligne(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    modele = page.split('data-modele="langues"')[1].split("</template>")[0]
    assert 'data-nom-autre class="hidden"' in modele
    assert "CECRL" not in page and 'name="langues-__prefix__-niveau"' in modele


def test_le_niveau_de_langue_est_obligatoire_et_en_mots_simples(nouveau_profil):
    form = ConsultantApplicationForm(_donnees(**{"langues-0-niveau": ""}), {"cv_public": _cv()}, instance=nouveau_profil)
    assert not form.is_valid()
    assert [valeur for valeur, _ in form.langues_formset.forms[0].fields["niveau"].choices if valeur] == [
        "DEBUTANT", "MOYEN", "COURANT", "MAITRISE"]


def test_un_ancien_niveau_est_reconnu_et_conserve(membre_actif):
    from roster import referentiel

    assert [referentiel.niveau_simple(c) for c in ("A1", "B1", "B2", "C2", "MATERNELLE", "MOYEN", "x")] == [
        "DEBUTANT", "MOYEN", "COURANT", "MAITRISE", "MAITRISE", "MOYEN", ""]
    assert referentiel.libelle_niveau("B2") == "courant" and referentiel.libelle_niveau("x") == ""


# ---------- Niveaux : conservés, plus demandés ----------

def test_niveau_et_annees_deja_declares_par_domaine_sont_conserves(membre_actif):
    profil = ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_public=_cv(), date_validation=timezone.now(), mots_cles=["eau"])
    eau = Expertise.objects.get(code="eau")
    ConsultantExpertise.objects.create(profil=profil, expertise=eau, niveau_declare="REFERENT", annees_experience=7)
    form = ConsultantApplicationForm(_donnees(mots_cles=["eau"]), instance=profil)
    assert form.is_valid(), form.errors
    form.save(membre_actif)
    ligne = ConsultantExpertise.objects.get(profil=profil, expertise=eau)
    assert ligne.niveau_declare == "REFERENT" and ligne.annees_experience == 7


def test_aucun_champ_de_niveau_par_domaine_dans_le_formulaire(nouveau_profil):
    form = ConsultantApplicationForm(instance=nouveau_profil)
    assert not [nom for nom in form.fields if nom.startswith(("niveau_expertise_", "annees_expertise_"))]
    assert "autre_diplome_pertinent" not in form.fields and "annee_autre_diplome" not in form.fields


# ---------- Certifications : liste commune, non liée aux domaines ----------

def test_la_liste_de_depart_des_certifications_existe_et_n_est_liee_a_aucun_domaine():
    assert Certification.objects.filter(est_actif=True).count() >= 10
    assert {champ.name for champ in Certification._meta.get_fields()}.isdisjoint({"expertises", "domaines", "expertise"})


def test_la_page_propose_les_certifications_quel_que_soit_le_domaine(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    assert "Gestion de projet (PMP)" in page and "ISO 14001" in page
    assert "Autre certification…" in page


def test_une_certification_de_la_liste_remplit_l_intitule_et_l_organisme():
    pmp = Certification.objects.get(code="pmp")
    form = ConsultantCertificationForm({"certification_choix": str(pmp.pk), "partage_pourvoyeur": "on"})
    assert form.is_valid(), form.errors
    ligne = form.save(commit=False)
    assert ligne.certification == pmp and ligne.intitule == pmp.libelle and ligne.organisme == "PMI"


def test_autre_certification_exige_son_intitule():
    form = ConsultantCertificationForm({"certification_choix": "autre"})
    assert not form.is_valid() and "intitule" in form.errors
    form = ConsultantCertificationForm({"certification_choix": "autre", "intitule": "Certificat maison"})
    assert form.is_valid(), form.errors
    ligne = form.save(commit=False)
    assert ligne.certification is None and ligne.intitule == "Certificat maison"


def test_une_ligne_de_certification_vide_est_ignoree(nouveau_profil):
    from roster.forms import ConsultantCertificationLigneFormSet

    formset = ConsultantCertificationLigneFormSet(
        {"certifications-TOTAL_FORMS": "1", "certifications-INITIAL_FORMS": "0",
         "certifications-MIN_NUM_FORMS": "0", "certifications-MAX_NUM_FORMS": "1000",
         "certifications-0-certification_choix": ""},
        queryset=ConsultantCertification.objects.none(), prefix="certifications")
    assert formset.is_valid()


# ---------- Parcours complet ----------

def test_parcours_complet_cree_le_profil_les_langues_et_les_certifications(client, membre_actif):
    pmp = Certification.objects.get(code="pmp")
    client.force_login(membre_actif)
    donnees = _donnees(**{
        "mots_cles": ["eau", "mines"], "cv_public": _cv(),
        "langues-TOTAL_FORMS": "2", "langues-0-langue": "fr", "langues-0-niveau": "MAITRISE",
        "langues-1-langue": "autre", "langues-1-niveau": "MOYEN", "langues-1-nom_autre": "Soninké",
        "certifications-TOTAL_FORMS": "2",
        "certifications-0-certification_choix": str(pmp.pk), "certifications-0-date_obtention": "2020-05-01",
        "certifications-1-certification_choix": "autre", "certifications-1-intitule": "Gestion de projet SI",
    })
    reponse = client.post(reverse("roster_profile"), donnees)
    assert reponse.status_code == 302, getattr(reponse, "context", None) and reponse.context["form"].errors
    profil = ConsultantProfile.objects.get(user=membre_actif)
    assert profil.statut == "SOUMIS" and profil.cv_public
    assert profil.langues == "Français (maîtrise), Soninké (moyen)"
    assert profil.langues_niveaux == {"fr": "MAITRISE", "autre": "MOYEN"}
    lignes = {c.intitule: c for c in profil.certifications_structurees.all()}
    assert lignes[pmp.libelle].certification == pmp
    assert lignes["Gestion de projet SI"].certification is None


def test_un_brouillon_est_repris_avec_ses_valeurs(client, membre_actif):
    profil = ConsultantProfile.objects.create(
        user=membre_actif, titre_professionnel="Hydrologue", resume_public="Présentation du brouillon.",
        domaines_autres="Hydrogéologie")
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    assert "Hydrologue" in page and "Présentation du brouillon." in page and "Hydrogéologie" in page


def test_le_tableau_de_bord_du_consultant_valide_mene_a_mes_experiences(client, membre_actif):
    ConsultantProfile.objects.create(
        user=membre_actif, statut="VALIDE", titre_professionnel="EIES", resume_public="R.", domaines_expertise="Eau",
        cv_public=_cv(), date_validation=timezone.now())
    client.force_login(membre_actif)
    assert reverse("roster_repetables") in client.get(reverse("roster_dashboard")).content.decode()


def test_les_anciennes_mentions_de_certifications_restent_visibles(client, membre_actif):
    ConsultantProfile.objects.create(user=membre_actif, certifications="PMP 2018", attestations="Attestation IFC")
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    assert "PMP 2018" in page and "Attestation IFC" in page
