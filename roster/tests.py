"""Roster: profil consultant, disponibilité, recommandation et page publique."""
import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from roster.forms import ConsultantApplicationForm
from roster.models import ConsultantProfile, Expertise, generer_id_consultant
from roster import reglement

PDF = b"%PDF-1.4 cv"


def _profil(membre, statut="VALIDE", **extra):
    # Compatibilité des anciennes fixtures : la validation est désormais dérivée du code décision.
    extra.pop("eligibilite_validee", None)
    defaults = dict(
        titre_professionnel="Spécialiste EIES", resume_public="Dix ans d'évaluations.",
        domaines_expertise="Eau, Mines", langues="Français, Anglais", annees_experience_ees=10,
        niveau_seniorite="SENIOR", experience_geographique="Mali, Sénégal",
        diplome_principal_niveau="MASTER", diplome_principal_intitule="Gestion de l'environnement",
        diplome_principal_environnement=True, annee_diplome_principal=2015,
        mots_cles=["eau", "mines"], langues_niveaux={"fr": "MATERNELLE", "en": "B2"},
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
    return User.objects.create_user(email="emploi@test.ml", password="mdp-de-test-123", role="POURVOYEUR")


# ---------- Identifiant consultant ----------

def test_identifiant_consultant_attribue_a_la_premiere_validation(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS", eligibilite_decision="ELIGIBLE_OPTION1")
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
    # Compatibilité des anciens tests : langue_fr="B2" etc. décrivent une ligne du formset "langues".
    overrides = {
        cle[len("langue_"):]: extra.pop(cle)
        for cle in list(extra)
        if cle.startswith("langue_") and cle not in ("langue_autre_nom",)
    }
    langue_autre_nom = extra.pop("langue_autre_nom", None)
    langues = {"fr": "MATERNELLE", "en": "B2"}
    langues.update(overrides)

    donnees = dict(
        titre_professionnel=profil.titre_professionnel, resume_public=profil.resume_public,
        mots_cles=["eau", "mines"],
        annees_experience_ees=profil.annees_experience_ees, niveau_seniorite=profil.niveau_seniorite,
        diplome_principal_niveau=profil.diplome_principal_niveau, diplome_principal_intitule=profil.diplome_principal_intitule,
        diplome_principal_environnement="on", annee_diplome_principal=profil.annee_diplome_principal,
        statut_professionnel="", secteurs_experience="", experience_geographique=profil.experience_geographique,
        certifications="", attestations="", lien_linkedin="", accepte_reglement="on",
    )
    donnees.update(extra)

    donnees.update({"certifications-TOTAL_FORMS": "0", "certifications-INITIAL_FORMS": "0",
                    "certifications-MIN_NUM_FORMS": "0", "certifications-MAX_NUM_FORMS": "1000"})
    donnees["langues-TOTAL_FORMS"] = str(len(langues))
    donnees["langues-INITIAL_FORMS"] = "0"
    donnees["langues-MIN_NUM_FORMS"] = "0"
    donnees["langues-MAX_NUM_FORMS"] = "1000"
    for index, (code, niveau) in enumerate(langues.items()):
        donnees[f"langues-{index}-langue"] = code
        donnees[f"langues-{index}-niveau"] = referentiel.niveau_simple(niveau)
        if code == "autre" and langue_autre_nom:
            donnees[f"langues-{index}-nom_autre"] = langue_autre_nom

    return donnees


def test_reglement_obligatoire(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    donnees = _donnees(profil)
    donnees.pop("accepte_reglement")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert not form.is_valid() and "accepte_reglement" in form.errors


def test_reglement_non_precoche_et_version_enregistree(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    formulaire_vide = ConsultantApplicationForm(instance=profil)
    assert formulaire_vide.fields["accepte_reglement"].initial is False

    form = ConsultantApplicationForm(_donnees(profil), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.reglement_accepte_le is not None
    assert profil.reglement_version_acceptee == reglement.VERSION


def test_ancien_consultant_accepte_nouvelle_version_sans_revalidation(client, membre_actif):
    profil = _profil(membre_actif)
    client.force_login(membre_actif)
    page = client.get(reverse("roster_dashboard")).content.decode()
    assert "nouvelle version du règlement" in page
    assert "reglement/" in page

    assert client.post(reverse("roster_accepter_reglement"), {}).status_code == 302
    profil.refresh_from_db()
    assert profil.reglement_version_acceptee == ""

    assert client.post(reverse("roster_accepter_reglement"), {"accepte_reglement": "on"}).status_code == 302
    profil.refresh_from_db()
    assert profil.statut == "VALIDE"
    assert profil.reglement_version_acceptee == reglement.VERSION
    assert profil.reglement_accepte_le is not None


def test_projet_reglement_indisponible_en_production_avant_validation(client, settings, membre_actif):
    settings.DEBUG = False
    settings.ROSTER_REGLEMENT_APPROUVE = False
    assert client.get(reverse("reglement_roster")).status_code == 404
    profil = _profil(membre_actif, statut="BROUILLON")
    form = ConsultantApplicationForm(_donnees(profil), instance=profil)
    assert not form.is_valid()
    assert "accepte_reglement" in form.errors


def test_reglement_consultable_avant_acceptation(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("reglement_roster"))
    assert page.status_code == 200
    assert reglement.VERSION in page.content.decode()
    assert "Autorité de protection des données" in page.content.decode()


def test_profil_valide_modifie_reste_valide_et_est_signale(membre_actif):
    profil = _profil(membre_actif)
    form = ConsultantApplicationForm(_donnees(profil, titre_professionnel="Autre titre"), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert profil.a_change_depuis_validation


def test_sauvegarder_un_profil_valide_ne_le_soumet_pas_a_nouveau(membre_actif):
    profil = _profil(membre_actif)
    form = ConsultantApplicationForm(_donnees(profil), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert profil.statut == "VALIDE"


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
    assert ConsultantProfile.publies().filter(pk=reco.pk).exists(), (
        membre_actif.is_active,
        membre_actif.is_active_account,
        membre_actif.membership.statut,
        membre_actif.membership.date_expiration,
        reco.est_disponible,
        reco.statut,
    )
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("pourvoyeur_experts"), {"filtre": "recommandes"})
    profils = list(reponse.context["object_list"])
    assert reco in profils and autre not in profils


# ---------- Retrait du Roster de la vitrine ----------

def test_anciens_liens_roster_rediriges_sans_page_publique(client, membre_actif, pourvoyeur):
    profil = _profil(membre_actif)
    assert client.get("/web/roster/").url == reverse("acceuil")
    assert client.get(f"/web/roster/{profil.pk}/").url == reverse("acceuil")
    assert "/web/roster/" not in client.get(reverse("acceuil")).content.decode()

    client.force_login(pourvoyeur)
    assert client.get("/web/roster/").url == reverse("pourvoyeur_experts")
    assert client.get(f"/web/roster/{profil.pk}/").url == reverse("pourvoyeur_expert_detail", args=[profil.pk])


def test_compte_desactive_n_est_pas_redirige_vers_les_experts(client, pourvoyeur):
    pourvoyeur.is_active_account = False
    pourvoyeur.save()
    client.force_login(pourvoyeur)
    assert client.get("/web/roster/").url == reverse("acceuil")


# ---------- Éligibilité et diplômes ----------

from roster import eligibilite  # noqa: E402


@pytest.mark.parametrize("niveau,env,annees,attendu", [
    ("LICENCE", True, 2, "OPTION1"),
    ("MASTER", True, 10, "OPTION1"),
    ("DOCTORAT", True, 2, "OPTION1"),
    ("LICENCE", True, 1, "NON_ELIGIBLE"),     # diplôme conforme mais expérience insuffisante
    ("LICENCE", False, 5, "OPTION2"),         # autre domaine: 5 ans, soumis au Conseil
    ("AUTRE", True, 5, "OPTION2"),            # diplôme inférieur à la licence: option 2
    ("LICENCE", False, 4, "NON_ELIGIBLE"),
    ("AUTRE", False, 0, "NON_ELIGIBLE"),
    ("MASTER", True, None, "INCOMPLET"),
    ("", True, 3, "INCOMPLET"),
])
def test_regles_d_eligibilite(niveau, env, annees, attendu):
    assert eligibilite.evaluer(niveau, env, annees).resultat == attendu


def test_l_explication_dit_ce_qui_manque():
    assert "il manque 1 an d'expérience" in eligibilite.evaluer("LICENCE", True, 1).explication
    assert "il en manque 3 ans" in eligibilite.evaluer("LICENCE", False, 2).explication
    assert "Conseil" in eligibilite.evaluer("LICENCE", False, 6).explication


def test_validation_impossible_sans_decision_d_eligibilite(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    with pytest.raises(ValidationError) as erreur:
        profil.valider(validateur=bureau)
    assert any("éligibilité" in m for m in erreur.value.messages)
    assert profil.statut == "SOUMIS"


def test_decision_option_1_ou_2_permet_la_validation(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    profil.decider_eligibilite("SOUMIS_CONSEIL", par=bureau, commentaire="Présenté au Conseil")
    profil.decider_eligibilite(
        "ELIGIBLE_OPTION2", par=bureau, commentaire="Avis favorable du Conseil",
        date_decision=timezone.localdate(), auteur_decision="Conseil d'administration",
    )
    profil.refresh_from_db()
    assert profil.eligibilite_validee and profil.eligibilite_decidee_par == bureau
    profil.valider(validateur=bureau)
    assert profil.statut == "VALIDE"


def test_soumis_au_conseil_bloque_et_exige_un_commentaire(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    with pytest.raises(ValidationError, match="motif"):
        profil.decider_eligibilite("SOUMIS_CONSEIL", par=bureau, commentaire="  ")
    profil.decider_eligibilite("SOUMIS_CONSEIL", par=bureau, commentaire="Présenté au Conseil du 10/11")
    assert profil.statut == "SOUMIS" and not profil.eligibilite_validee
    with pytest.raises(ValidationError, match="Conseil"):
        profil.valider(validateur=bureau)


def test_non_eligible_refuse_la_candidature_avec_le_commentaire(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    profil.decider_eligibilite("NON_ELIGIBLE", par=bureau, commentaire="Moins de 2 ans d'expérience")
    profil.refresh_from_db()
    assert profil.statut == "REFUSE" and profil.motif_refus == "Moins de 2 ans d'expérience"


def test_les_decisions_sont_tracees(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    profil.decider_eligibilite("SOUMIS_CONSEIL", par=bureau, commentaire="Au Conseil")
    profil.decider_eligibilite(
        "ELIGIBLE_OPTION2", par=bureau, commentaire="Accord du Conseil",
        date_decision=timezone.localdate(), auteur_decision="Conseil d'administration",
    )
    historique = list(profil.decisions_eligibilite.values_list("decision", flat=True))
    assert historique == ["ELIGIBLE_OPTION2", "SOUMIS_CONSEIL"]  # la plus récente d'abord


def test_decision_inconnue_refusee(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    with pytest.raises(ValidationError):
        profil.decider_eligibilite("PEUT_ETRE", par=bureau)
    with pytest.raises(ValidationError):
        profil.decider_eligibilite("NON_EVALUEE", par=bureau)


def test_decision_depuis_le_backoffice(client, membre_actif, bureau, pourvoyeur):
    profil = _profil(membre_actif, statut="SOUMIS")
    client.force_login(pourvoyeur)
    assert client.post(reverse("bo_roster_eligibilite", args=[profil.pk]), {"decision": "ELIGIBLE_OPTION1"}).status_code == 403

    client.force_login(bureau)
    client.post(reverse("bo_roster_eligibilite", args=[profil.pk]), {"decision": "ELIGIBLE_OPTION1"})
    profil.refresh_from_db()
    assert profil.eligibilite_decision == "ELIGIBLE_OPTION1"

    page = client.get(reverse("bo_roster_detail", args=[profil.pk])).content.decode()
    assert "Éligibilité au Roster" in page and "Calcul automatique" in page


# ---------- Formulaire: diplômes ----------

def _donnees_formulaire(profil, **extra):
    langue_kwargs = {
        cle: extra.pop(cle) for cle in list(extra)
        if cle.startswith("langue_")
    }
    donnees = _donnees(profil, **langue_kwargs)
    donnees.update(
        diplome_principal_niveau="MASTER", diplome_principal_intitule="Gestion de l'environnement",
        diplome_principal_environnement="on", annee_diplome_principal="2015", annees_experience_ees="6",
    )
    donnees.update(extra)
    return donnees


def test_formulaire_exige_diplome_et_experience(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    donnees = _donnees_formulaire(profil)
    for champ in ("diplome_principal_niveau", "annee_diplome_principal", "annees_experience_ees"):
        sans = {k: v for k, v in donnees.items() if k != champ}
        form = ConsultantApplicationForm(sans, instance=profil)
        assert not form.is_valid() and champ in form.errors, champ


def test_formulaire_refuse_une_annee_impossible(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    for annee in ("1800", str(timezone.now().year + 1)):
        form = ConsultantApplicationForm(_donnees_formulaire(profil, annee_diplome_principal=annee), instance=profil)
        assert not form.is_valid() and "annee_diplome_principal" in form.errors


def test_formulaire_prerempli_depuis_l_adhesion(membre_actif):
    membership = membre_actif.membership
    membership.diplome_niveau, membership.diplome_intitule, membership.annee_diplome = "MASTER", "Hydrologie", "2012"
    membership.eligibilite_option = "OPTION1"
    membership.save()
    profil = ConsultantProfile(user=membre_actif)
    form = ConsultantApplicationForm(instance=profil)
    assert form.initial["diplome_principal_niveau"] == "MASTER"
    assert form.initial["diplome_principal_intitule"] == "Hydrologie"
    assert form.initial["annee_diplome_principal"] == 2012
    assert form.initial["diplome_principal_environnement"] is True


def test_modifier_les_diplomes_apres_validation_ne_reinitialise_pas_le_statut(membre_actif):
    profil = _profil(membre_actif, eligibilite_decision="ELIGIBLE_OPTION1", eligibilite_validee=True)
    donnees = _donnees_formulaire(profil, annees_experience_ees="1")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert profil.eligibilite_decision == "ELIGIBLE_OPTION1" and profil.a_change_depuis_validation


def test_changer_le_titre_apres_validation_conserve_la_decision_et_le_statut(membre_actif):
    profil = _profil(
        membre_actif, eligibilite_decision="ELIGIBLE_OPTION1", eligibilite_validee=True,
        diplome_principal_niveau="MASTER", diplome_principal_intitule="Gestion de l'environnement",
        diplome_principal_environnement=True, annee_diplome_principal=2015, annees_experience_ees=6,
    )
    form = ConsultantApplicationForm(_donnees_formulaire(profil, titre_professionnel="Nouveau titre"), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert profil.eligibilite_decision == "ELIGIBLE_OPTION1"


# ---------- Structure d'inscription: CECRL, mots-clés, contacts professionnels ----------

from roster import referentiel  # noqa: E402


def test_texte_des_langues_avec_niveau():
    assert referentiel.texte_langues({"fr": "MATERNELLE", "en": "B2"}) == "Français (langue maternelle), Anglais (B2)"
    assert referentiel.texte_langues({"autre": "A2"}, "Soninké") == "Soninké (A2)"
    assert referentiel.texte_langues({}) == ""


@pytest.mark.parametrize("saisi,attendu", [
    ("+223 70 00 00 00", "+22370000000"),
    ("00223 70-00-00-00", "+22370000000"),
    ("+1 (514) 555-0100", "+15145550100"),
    ("", ""),
])
def test_telephone_international_normalise(saisi, attendu):
    assert referentiel.normaliser_telephone(saisi) == attendu


@pytest.mark.parametrize("saisi", ["70 00 00 00", "+223", "+0123456789", "abc", "+223 70 00 00 00 00 00 00 00 00"])
def test_telephone_sans_indicatif_refuse(saisi):
    with pytest.raises(ValidationError, match="indicatif"):
        referentiel.normaliser_telephone(saisi)


def test_les_libelles_de_mots_cles_n_ont_pas_de_virgule():
    assert all("," not in libelle for _, libelle in referentiel.MOTS_CLES)
    assert len({code for code, _ in referentiel.MOTS_CLES}) == len(referentiel.MOTS_CLES)


def test_formulaire_genere_les_textes_lisibles(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    form = ConsultantApplicationForm(
        _donnees_formulaire(profil, mots_cles=["eies", "eau"], domaines_autres="Hydrogéologie"),
        instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.mots_cles == ["eies", "eau"]
    # Le niveau se choisit en mots simples ; un ancien niveau (CECRL) de même sens est conservé tel quel.
    assert profil.langues_niveaux == {"fr": "MATERNELLE", "en": "B2"}
    assert profil.langues == "Français (maîtrise), Anglais (courant)"
    assert profil.domaines_expertise == "Étude d'impact environnemental et social (EIES), Eau et assainissement, Hydrogéologie"


def test_formulaire_exige_un_domaine_et_une_langue(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    sans_domaine = _donnees_formulaire(profil)
    sans_domaine.pop("mots_cles")
    assert "mots_cles" in ConsultantApplicationForm(sans_domaine, instance=profil).errors

    sans_langue = _donnees_formulaire(profil)
    sans_langue["langues-TOTAL_FORMS"] = "0"
    for cle in [k for k in sans_langue if k.startswith("langues-0-")]:
        sans_langue.pop(cle)
    form = ConsultantApplicationForm(sans_langue, instance=profil)
    assert not form.is_valid()
    assert any("au moins une langue" in e for e in form.non_field_errors())


def test_formulaire_refuse_trop_de_domaines_et_une_valeur_hors_liste(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    tous = [code for code, _ in referentiel.MOTS_CLES]
    assert "mots_cles" in ConsultantApplicationForm(_donnees_formulaire(profil, mots_cles=tous), instance=profil).errors
    assert "mots_cles" in ConsultantApplicationForm(_donnees_formulaire(profil, mots_cles=["inconnu"]), instance=profil).errors


def test_autre_langue_exige_son_nom(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    form = ConsultantApplicationForm(_donnees_formulaire(profil, langue_autre="B1"), instance=profil)
    assert not form.is_valid()
    assert any(ligne.errors.get("nom_autre") for ligne in form.langues_formset)
    form = ConsultantApplicationForm(_donnees_formulaire(profil, langue_autre="B1", langue_autre_nom="Soninké"), instance=profil)
    assert form.is_valid(), form.errors
    assert "Soninké" in form.save(membre_actif).langues


def test_telephone_professionnel_exige_l_indicatif(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    form = ConsultantApplicationForm(_donnees_formulaire(profil, telephone_professionnel="70 00 00 00"), instance=profil)
    assert not form.is_valid() and "telephone_professionnel" in form.errors
    form = ConsultantApplicationForm(_donnees_formulaire(profil, telephone_professionnel="+223 70 00 00 00"), instance=profil)
    assert form.is_valid() and form.save(membre_actif).telephone_professionnel == "+22370000000"


def test_editer_contacts_ou_langues_ne_declenche_pas_de_revalidation(membre_actif):
    profil = _profil(membre_actif)
    profil.mots_cles, profil.langues_niveaux = ["eau", "mines"], {"fr": "MATERNELLE", "en": "B2"}
    profil.save()
    donnees = _donnees_formulaire(profil, annees_experience_ees="10", email_professionnel="pro@cabinet.ml",
                                  telephone_professionnel="+22370000000")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert form.is_valid(), form.errors
    assert form.save(membre_actif).statut == "VALIDE"

    profil.refresh_from_db()
    changement = _donnees_formulaire(profil, annees_experience_ees="10", langue_bm="B1",
                                     email_professionnel="pro@cabinet.ml", telephone_professionnel="+22370000000")
    form = ConsultantApplicationForm(changement, instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert profil.a_change_depuis_validation


def test_les_contacts_professionnels_sont_montres_apres_acceptation(client, membre_actif, pourvoyeur):
    from interactions.services import accorder_acces

    membre_actif.email = membre_actif.email
    profil = _profil(
        membre_actif,
        email_professionnel="pro@cabinet.ml",
        telephone_professionnel="+22370009999",
        est_disponible=True,
    )
    client.force_login(pourvoyeur)
    page = client.get(reverse("pourvoyeur_expert_detail", args=[profil.pk])).content.decode()
    assert "pro@cabinet.ml" not in page and "+22370009999" not in page

    accorder_acces(pourvoyeur, membre_actif)
    page = client.get(reverse("pourvoyeur_expert_detail", args=[profil.pk])).content.decode()
    assert "pro@cabinet.ml" in page and "+22370009999" in page


def test_page_du_formulaire_roster_affiche_les_nouveaux_champs(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    assert "Étude d&#x27;impact environnemental et social (EIES)" in page or "Étude d'impact environnemental" in page
    assert "CECRL" not in page and "Niveau déclaré" not in page and "niveau_expertise" not in page
    assert "Maîtrise ou langue maternelle" in page
    assert 'name="mots_cles"' in page and 'name="langues-TOTAL_FORMS"' in page and 'name="certifications-TOTAL_FORMS"' in page


def test_formulaire_roster_en_quatre_etapes_plus_recapitulatif(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    for n in range(1, 6):
        assert f'id="step-{n}"' in page
    assert 'id="step-6"' not in page
    assert 'id="roster-recap"' in page
    for nom in ("cv_public", "diplome_principal_niveau", "titre_professionnel", "mots_cles",
                "langues-TOTAL_FORMS", "certifications-TOTAL_FORMS", "accepte_reglement"):
        assert f'name="{nom}"' in page
    assert 'name="cv_document"' not in page and 'name="autre_diplome_pertinent"' not in page


def test_candidature_en_cours_reste_modifiable_via_la_page(client, membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON", date_validation=None)
    client.force_login(membre_actif)
    reponse = client.get(reverse("roster_profile"))
    assert reponse.status_code == 200
    assert profil.titre_professionnel in reponse.content.decode()


def test_la_page_des_experiences_s_ouvre_avec_le_formulaire_vide(client, membre_actif):
    """Régression : le formulaire d'ajout d'expérience (instance non enregistrée) lisait une relation many-to-many."""
    ConsultantProfile.objects.create(user=membre_actif, statut="BROUILLON")
    client.force_login(membre_actif)
    reponse = client.get(reverse("roster_repetables"))
    assert reponse.status_code == 200
    page = reponse.content.decode()
    assert "Ajouter une expérience" in page and "Ajouter une certification" not in page


def test_decision_du_conseil_prend_la_date_du_jour_et_l_utilisateur_connecte(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    profil.decider_eligibilite("SOUMIS_CONSEIL", par=bureau, commentaire="Présenté au Conseil")
    profil.decider_eligibilite("ELIGIBLE_OPTION2", par=bureau)
    decision = profil.decisions_eligibilite.first()
    assert decision.organe_decision == "CONSEIL"
    assert decision.date_decision == timezone.localdate()
    assert bureau.email in decision.auteur_decision or bureau.get_full_name() in decision.auteur_decision
