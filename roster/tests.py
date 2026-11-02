"""Roster: identifiant consultant, revalidation, disponibilité, recommandation, page publique."""
import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from roster.forms import ConsultantApplicationForm
from roster.models import ConsultantProfile, generer_id_consultant

PDF = b"%PDF-1.4 cv"


def _profil(membre, statut="VALIDE", **extra):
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
    return User.objects.create_user(email="emploi@test.ml", password="mdp-de-test-123", role="CLIENT")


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
    donnees = dict(
        titre_professionnel=profil.titre_professionnel, resume_public=profil.resume_public,
        mots_cles=["eau", "mines"], langue_fr="MATERNELLE", langue_en="B2",
        annees_experience_ees=profil.annees_experience_ees, niveau_seniorite=profil.niveau_seniorite,
        diplome_principal_niveau=profil.diplome_principal_niveau, diplome_principal_intitule=profil.diplome_principal_intitule,
        diplome_principal_environnement="on", annee_diplome_principal=profil.annee_diplome_principal,
        statut_professionnel="", secteurs_experience="", experience_geographique=profil.experience_geographique,
        certifications="", attestations="", lien_linkedin="", accepte_reglement="on",
    )
    donnees.update(extra)
    return donnees


def test_reglement_obligatoire(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    donnees = _donnees(profil)
    donnees.pop("accepte_reglement")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert not form.is_valid() and "accepte_reglement" in form.errors


def test_profil_valide_modifie_repasse_en_validation(membre_actif):
    profil = _profil(membre_actif)
    form = ConsultantApplicationForm(_donnees(profil, titre_professionnel="Autre titre"), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "SOUMIS"
    assert form.revalidation_declenchee
    assert profil.reglement_accepte_le


def test_profil_valide_enregistre_sans_changement_reste_valide(membre_actif):
    profil = _profil(membre_actif)
    form = ConsultantApplicationForm(_donnees(profil), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "VALIDE"
    assert not form.revalidation_declenchee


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
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("client_experts"), {"filtre": "recommandes"})
    profils = list(reponse.context["object_list"])
    assert reco in profils and autre not in profils


# ---------- Page Roster publique ----------

def test_roster_public_ne_montre_ni_identite_ni_contact(client, membre_actif):
    membre_actif.first_name, membre_actif.last_name = "Fatoumata", "TRAORE-SECRET"
    membre_actif.save()
    profil = _profil(membre_actif, id_consultant="CON-2026-001", lien_linkedin="https://linkedin.com/in/secret")
    html = client.get(reverse("public_roster")).content.decode()

    assert "Spécialiste EIES" in html
    for interdit in ("Fatoumata", "TRAORE-SECRET", membre_actif.email, "CON-2026-001", "linkedin.com/in/secret"):
        assert interdit not in html
    assert reverse("public_roster_detail", args=[profil.pk]) in html


def test_roster_public_exclut_les_profils_non_publiables(client, membre_actif):
    from datetime import timedelta

    visible = _profil(membre_actif)
    _profil(_autre_membre(membre_actif, "soumis@test.ml"), statut="SOUMIS", titre_professionnel="PROFIL-SOUMIS")
    _profil(_autre_membre(membre_actif, "indispo@test.ml"), est_disponible=False, titre_professionnel="PROFIL-INDISPO")
    suspendu = _autre_membre(membre_actif, "suspendu@test.ml")
    suspendu.statut_qualite = "SUSPENDU"
    suspendu.save()
    _profil(suspendu, titre_professionnel="PROFIL-SUSPENDU")
    expire = _autre_membre(membre_actif, "expire@test.ml")
    expire.membership.date_expiration = timezone.now().date() - timedelta(days=1)
    expire.membership.save()
    _profil(expire, titre_professionnel="PROFIL-EXPIRE")

    html = client.get(reverse("public_roster")).content.decode()
    assert visible.titre_professionnel in html
    for absent in ("PROFIL-SOUMIS", "PROFIL-INDISPO", "PROFIL-SUSPENDU", "PROFIL-EXPIRE"):
        assert absent not in html


def test_roster_public_recherche_et_recommandes(client, membre_actif):
    _profil(membre_actif, titre_professionnel="Hydrogéologue", recommande_amee=True)
    _profil(_autre_membre(membre_actif, "b@test.ml"), titre_professionnel="Sociologue")
    html = client.get(reverse("public_roster"), {"q": "hydro"}).content.decode()
    assert "Hydrogéologue" in html and "Sociologue" not in html
    html = client.get(reverse("public_roster"), {"recommandes": "1"}).content.decode()
    assert "Hydrogéologue" in html and "Sociologue" not in html


def test_detail_roster_reserve_aux_comptes_connectes(client, membre_actif):
    profil = _profil(membre_actif)
    reponse = client.get(reverse("public_roster_detail", args=[profil.pk]))
    assert reponse.status_code == 302 and reponse.url.startswith("/login/")


def test_detail_roster_pour_un_pourvoyeur_sans_contact(client, membre_actif, pourvoyeur):
    membre_actif.first_name = "Fatoumata"
    membre_actif.save()
    profil = _profil(membre_actif, lien_linkedin="https://linkedin.com/in/secret", id_consultant="CON-2026-009")
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("public_roster_detail", args=[profil.pk]))
    html = reponse.content.decode()

    assert reponse.status_code == 200
    assert "Dix ans d&#x27;évaluations." in html or "Dix ans d'évaluations." in html
    for interdit in ("Fatoumata", membre_actif.email, "linkedin.com/in/secret", "CON-2026-009"):
        assert interdit not in html
    assert reverse("client_expert_detail", args=[profil.pk]) in html


def test_detail_roster_profil_non_publiable_introuvable(client, membre_actif, pourvoyeur):
    soumis = _profil(membre_actif, statut="SOUMIS")
    client.force_login(pourvoyeur)
    assert client.get(reverse("public_roster_detail", args=[soumis.pk])).status_code == 404


def test_compte_desactive_n_a_pas_acces_au_detail(client, membre_actif, pourvoyeur):
    profil = _profil(membre_actif)
    pourvoyeur.is_active_account = False
    pourvoyeur.save()
    client.force_login(pourvoyeur)
    reponse = client.get(reverse("public_roster_detail", args=[profil.pk]))
    assert reponse.status_code == 302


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
    profil.decider_eligibilite("ELIGIBLE_OPTION2", par=bureau, commentaire="Avis favorable du Conseil du 3/11")
    profil.refresh_from_db()
    assert profil.eligibilite_validee and profil.eligibilite_decidee_par == bureau
    profil.valider(validateur=bureau)
    assert profil.statut == "VALIDE"


def test_soumis_au_conseil_bloque_et_exige_un_commentaire(membre_actif, bureau):
    profil = _profil(membre_actif, statut="SOUMIS")
    with pytest.raises(ValidationError, match="commentaire"):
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
    profil.decider_eligibilite("ELIGIBLE_OPTION2", par=bureau, commentaire="Accord du Conseil")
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
    donnees = _donnees(profil)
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
    form = ConsultantApplicationForm(_donnees_formulaire(profil, autre_diplome_pertinent="BTS"), instance=profil)
    assert not form.is_valid() and "annee_autre_diplome" in form.errors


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


def test_modifier_les_diplomes_reinitialise_la_decision_et_revalide(membre_actif, bureau):
    profil = _profil(membre_actif, eligibilite_decision="ELIGIBLE_OPTION1", eligibilite_validee=True)
    donnees = _donnees_formulaire(profil, annees_experience_ees="1")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "SOUMIS"
    assert profil.eligibilite_decision == "NON_EVALUEE" and not profil.eligibilite_validee


def test_changer_autre_chose_conserve_la_decision(membre_actif):
    profil = _profil(
        membre_actif, eligibilite_decision="ELIGIBLE_OPTION1", eligibilite_validee=True,
        diplome_principal_niveau="MASTER", diplome_principal_intitule="Gestion de l'environnement",
        diplome_principal_environnement=True, annee_diplome_principal=2015, annees_experience_ees=6,
    )
    form = ConsultantApplicationForm(_donnees_formulaire(profil, titre_professionnel="Nouveau titre"), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.statut == "SOUMIS"  # le titre est un champ roster
    assert profil.eligibilite_decision == "ELIGIBLE_OPTION1"  # mais les diplômes n'ont pas changé


# ---------- Rappels de mise à jour ----------

from datetime import timedelta  # noqa: E402

from django.core.management import call_command  # noqa: E402


def _ancien_profil(membre, mois=8, **extra):
    profil = _profil(membre, **extra)
    ancien = timezone.now() - timedelta(days=30 * mois)
    ConsultantProfile.objects.filter(pk=profil.pk).update(date_validation=ancien, profil_verifie_le=ancien)
    profil.refresh_from_db()
    return profil


def test_rappel_d_un_profil_pas_verifie_depuis_plus_de_6_mois(membre_actif, mailoutbox):
    profil = _ancien_profil(membre_actif)
    call_command("rappeler_mises_a_jour")
    profil.refresh_from_db()
    assert profil.nb_rappels == 1 and profil.dernier_rappel_le
    assert len([m for m in mailoutbox if "à jour" in m.subject]) == 1


def test_pas_de_rappel_pour_un_profil_recent(membre_actif, mailoutbox):
    profil = _profil(membre_actif, profil_verifie_le=timezone.now() - timedelta(days=30))
    call_command("rappeler_mises_a_jour")
    profil.refresh_from_db()
    assert profil.nb_rappels == 0 and not [m for m in mailoutbox if "à jour" in m.subject]


def test_pas_de_rappel_repete_avant_l_intervalle_ni_apres_le_maximum(membre_actif, mailoutbox, settings):
    profil = _ancien_profil(membre_actif)
    call_command("rappeler_mises_a_jour")
    call_command("rappeler_mises_a_jour")  # trop tôt: 30 jours entre deux rappels
    profil.refresh_from_db()
    assert profil.nb_rappels == 1

    for _ in range(5):
        ConsultantProfile.objects.filter(pk=profil.pk).update(dernier_rappel_le=timezone.now() - timedelta(days=31))
        call_command("rappeler_mises_a_jour")
    profil.refresh_from_db()
    assert profil.nb_rappels == settings.RAPPEL_MAX  # plafonné


def test_dry_run_n_envoie_rien(membre_actif, mailoutbox):
    profil = _ancien_profil(membre_actif)
    call_command("rappeler_mises_a_jour", "--dry-run")
    profil.refresh_from_db()
    assert profil.nb_rappels == 0 and not [m for m in mailoutbox if "à jour" in m.subject]


def test_les_profils_non_publiables_ne_sont_pas_rappeles(membre_actif, mailoutbox):
    profil = _ancien_profil(membre_actif, est_disponible=False)
    call_command("rappeler_mises_a_jour")
    profil.refresh_from_db()
    assert profil.nb_rappels == 0


def test_confirmer_que_le_profil_est_a_jour(client, membre_actif):
    profil = _ancien_profil(membre_actif)
    ConsultantProfile.objects.filter(pk=profil.pk).update(nb_rappels=2, dernier_rappel_le=timezone.now())
    client.force_login(membre_actif)
    client.post(reverse("roster_confirmer_a_jour"))
    profil.refresh_from_db()
    assert profil.statut == "VALIDE"  # aucune revalidation
    assert profil.nb_rappels == 0 and profil.dernier_rappel_le is None
    assert profil.profil_verifie_le > timezone.now() - timedelta(minutes=1)


def test_enregistrer_le_dossier_remet_les_rappels_a_zero(membre_actif):
    profil = _ancien_profil(membre_actif)
    ConsultantProfile.objects.filter(pk=profil.pk).update(nb_rappels=3)
    profil.refresh_from_db()
    form = ConsultantApplicationForm(_donnees(profil), instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.nb_rappels == 0 and profil.profil_verifie_le > timezone.now() - timedelta(minutes=1)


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
        _donnees_formulaire(profil, mots_cles=["eies", "eau"], langue_fr="MATERNELLE", langue_en="C1", domaines_autres="Hydrogéologie"),
        instance=profil)
    assert form.is_valid(), form.errors
    profil = form.save(membre_actif)
    assert profil.mots_cles == ["eies", "eau"]
    assert profil.langues_niveaux == {"fr": "MATERNELLE", "en": "C1"}
    assert profil.langues == "Français (langue maternelle), Anglais (C1)"
    assert profil.domaines_expertise == "Étude d'impact environnemental et social (EIES), Eau et assainissement, Hydrogéologie"


def test_formulaire_exige_un_domaine_et_une_langue(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    sans_domaine = _donnees_formulaire(profil)
    sans_domaine.pop("mots_cles")
    assert "mots_cles" in ConsultantApplicationForm(sans_domaine, instance=profil).errors

    sans_langue = {k: v for k, v in _donnees_formulaire(profil).items() if not k.startswith("langue_")}
    assert "langue_fr" in ConsultantApplicationForm(sans_langue, instance=profil).errors


def test_formulaire_refuse_trop_de_domaines_et_une_valeur_hors_liste(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    tous = [code for code, _ in referentiel.MOTS_CLES]
    assert "mots_cles" in ConsultantApplicationForm(_donnees_formulaire(profil, mots_cles=tous), instance=profil).errors
    assert "mots_cles" in ConsultantApplicationForm(_donnees_formulaire(profil, mots_cles=["inconnu"]), instance=profil).errors


def test_autre_langue_exige_son_nom(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    form = ConsultantApplicationForm(_donnees_formulaire(profil, langue_autre="B1"), instance=profil)
    assert not form.is_valid() and "langue_autre_nom" in form.errors
    form = ConsultantApplicationForm(_donnees_formulaire(profil, langue_autre="B1", langue_autre_nom="Soninké"), instance=profil)
    assert form.is_valid(), form.errors
    assert "Soninké (B1)" in form.save(membre_actif).langues


def test_telephone_professionnel_exige_l_indicatif(membre_actif):
    profil = _profil(membre_actif, statut="BROUILLON")
    form = ConsultantApplicationForm(_donnees_formulaire(profil, telephone_professionnel="70 00 00 00"), instance=profil)
    assert not form.is_valid() and "telephone_professionnel" in form.errors
    form = ConsultantApplicationForm(_donnees_formulaire(profil, telephone_professionnel="+223 70 00 00 00"), instance=profil)
    assert form.is_valid() and form.save(membre_actif).telephone_professionnel == "+22370000000"


def test_contacts_professionnels_ne_declenchent_pas_de_revalidation_mais_les_langues_oui(membre_actif):
    profil = _profil(membre_actif)
    profil.mots_cles, profil.langues_niveaux = ["eau", "mines"], {"fr": "MATERNELLE", "en": "B2"}
    profil.save()
    donnees = _donnees_formulaire(profil, annees_experience_ees="10", email_professionnel="pro@cabinet.ml",
                                  telephone_professionnel="+22370000000")
    form = ConsultantApplicationForm(donnees, instance=profil)
    assert form.is_valid(), form.errors
    assert form.save(membre_actif).statut == "VALIDE"

    profil.refresh_from_db()
    changement = _donnees_formulaire(profil, annees_experience_ees="10", langue_en="C2",
                                     email_professionnel="pro@cabinet.ml", telephone_professionnel="+22370000000")
    form = ConsultantApplicationForm(changement, instance=profil)
    assert form.is_valid(), form.errors
    assert form.save(membre_actif).statut == "SOUMIS"


def test_les_contacts_professionnels_sont_montres_apres_acceptation(client, membre_actif, pourvoyeur):
    from interactions.services import accorder_acces

    membre_actif.email = membre_actif.email
    profil = _profil(membre_actif, email_professionnel="pro@cabinet.ml", telephone_professionnel="+22370009999")
    client.force_login(pourvoyeur)
    page = client.get(reverse("client_expert_detail", args=[profil.pk])).content.decode()
    assert "pro@cabinet.ml" not in page and "+22370009999" not in page

    accorder_acces(pourvoyeur, membre_actif)
    page = client.get(reverse("client_expert_detail", args=[profil.pk])).content.decode()
    assert "pro@cabinet.ml" in page and "+22370009999" in page


def test_page_du_formulaire_roster_affiche_les_nouveaux_champs(client, membre_actif):
    client.force_login(membre_actif)
    page = client.get(reverse("roster_profile")).content.decode()
    assert "CECRL" in page and "Étude d&#x27;impact environnemental et social (EIES)" in page or "Étude d'impact environnemental" in page
    assert "Contacts professionnels" in page and 'name="mots_cles"' in page and 'name="langue_fr"' in page
