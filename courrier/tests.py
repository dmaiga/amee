from datetime import timedelta
from unittest import mock

import pytest
from django.core import mail
from django.core.management import call_command
from django.utils import timezone

from amee import courrier, retention
from courrier.models import EmailEnFile, TypeCourrier
from web_public.models import ParametresAssociation

pytestmark = pytest.mark.django_db

IMMEDIATS = {
    TypeCourrier.CONFIRMATION_INSCRIPTION, TypeCourrier.ACCES_MOT_DE_PASSE,
    TypeCourrier.REINITIALISATION_MOT_DE_PASSE, TypeCourrier.NEWSLETTER_CONFIRMATION,
    TypeCourrier.CONTACT_SITE, TypeCourrier.COMPTE_EXISTANT,
}


def deposer(n=1, **kw):
    for i in range(n):
        courrier.envoyer(TypeCourrier.TICKET, f"u{i}@test.ml", f"Sujet {i}", "Corps secret", **kw)


def test_chaque_type_a_un_canal_et_les_types_sensibles_sont_immediats():
    assert set(courrier.CANAUX) == set(TypeCourrier)
    for type_courrier in TypeCourrier:
        attendu = courrier.IMMEDIAT if type_courrier in IMMEDIATS else courrier.DIFFERE
        assert courrier.canal(type_courrier) == attendu


def test_un_type_inconnu_est_refuse():
    with pytest.raises(ValueError):
        courrier.envoyer("INCONNU", "a@test.ml", "s", "c")


def test_immediat_part_tout_de_suite_sans_ecriture_en_base():
    assert courrier.envoyer(TypeCourrier.COMPTE_EXISTANT, "a@test.ml", "Sujet", "Corps") is True
    assert len(mail.outbox) == 1
    assert EmailEnFile.objects.count() == 0


def test_immediat_renvoie_false_si_l_envoi_echoue():
    with mock.patch("amee.courrier.send_mail_logged", return_value=False):
        assert courrier.envoyer(TypeCourrier.CONTACT_SITE, "a@test.ml", "s", "c") is False


def test_differe_depose_et_rien_ne_part_avant_la_commande():
    assert courrier.envoyer(TypeCourrier.TICKET, "a@test.ml", "Sujet", "Corps") is True
    assert mail.outbox == []
    assert EmailEnFile.objects.get().statut == "EN_ATTENTE"
    call_command("envoyer_courrier_en_file")
    assert len(mail.outbox) == 1 and mail.outbox[0].to == ["a@test.ml"]


def test_le_corps_est_vide_apres_l_envoi():
    deposer()
    call_command("envoyer_courrier_en_file")
    ligne = EmailEnFile.objects.get()
    assert ligne.statut == "ENVOYE" and ligne.envoye_le and ligne.corps == ""


def test_idempotence_meme_reference_un_seul_email():
    for _ in range(2):
        courrier.envoyer(TypeCourrier.MISSION_CONFIRMEE, "a@test.ml", "s", "c", reference="mission:1:a")
    assert EmailEnFile.objects.count() == 1


def test_doublon_de_reference_ne_casse_pas_la_transaction_de_l_appelant():
    from django.db import transaction

    courrier.envoyer(TypeCourrier.MISSION_CONFIRMEE, "a@test.ml", "s", "c", reference="r")
    with transaction.atomic():
        courrier.envoyer(TypeCourrier.MISSION_CONFIRMEE, "a@test.ml", "s", "c", reference="r")
        courrier.envoyer(TypeCourrier.TICKET, "b@test.ml", "s", "c")  # la transaction reste utilisable
    assert EmailEnFile.objects.count() == 2


def test_file_vide_sortie_immediate_sans_requete_d_envoi(django_assert_num_queries):
    with django_assert_num_queries(1):
        assert courrier.traiter_la_file() == (0, 0, 0)
    assert mail.outbox == []


def test_la_commande_traite_au_plus_un_lot():
    deposer(5)
    call_command("envoyer_courrier_en_file", "--lot", "2")
    assert len(mail.outbox) == 2
    assert EmailEnFile.objects.filter(statut="EN_ATTENTE").count() == 3


def test_dry_run_n_envoie_rien():
    deposer(3)
    call_command("envoyer_courrier_en_file", "--dry-run")
    assert mail.outbox == [] and EmailEnFile.objects.filter(statut="EN_ATTENTE").count() == 3


def test_les_e_mails_pas_encore_dus_attendent():
    deposer()
    EmailEnFile.objects.update(prochain_essai_le=timezone.now() + timedelta(hours=1))
    assert courrier.traiter_la_file() == (0, 0, 0)


def test_plafond_horaire_reduit_le_lot():
    params = ParametresAssociation.charger()
    params.courrier_plafond_heure = 3
    params.save()
    deposer(5)
    call_command("envoyer_courrier_en_file")
    assert len(mail.outbox) == 3
    call_command("envoyer_courrier_en_file")  # plafond atteint pour l'heure
    assert len(mail.outbox) == 3
    # une heure plus tard, la file reprend
    EmailEnFile.objects.filter(statut="ENVOYE").update(envoye_le=timezone.now() - timedelta(hours=2))
    call_command("envoyer_courrier_en_file")
    assert len(mail.outbox) == 5


def test_echec_puis_succes_au_passage_suivant():
    deposer()
    with mock.patch("django.core.mail.send_mail", side_effect=OSError("SMTP en panne")):
        assert courrier.traiter_la_file()[:2] == (0, 0)
    ligne = EmailEnFile.objects.get()
    assert ligne.statut == "EN_ATTENTE" and ligne.tentatives == 1 and "SMTP en panne" in ligne.derniere_erreur
    assert ligne.prochain_essai_le > timezone.now() + timedelta(minutes=4)
    assert courrier.traiter_la_file()[0] == 0  # pas encore l'heure de réessayer
    EmailEnFile.objects.update(prochain_essai_le=timezone.now())
    assert courrier.traiter_la_file()[0] == 1
    assert EmailEnFile.objects.get().statut == "ENVOYE"


def test_cinq_echecs_donnent_echec_et_gardent_le_corps():
    deposer()
    with mock.patch("django.core.mail.send_mail", side_effect=OSError("boum")):
        for _ in range(courrier.MAX_TENTATIVES):
            EmailEnFile.objects.update(prochain_essai_le=timezone.now())
            courrier.traiter_la_file()
    ligne = EmailEnFile.objects.get()
    assert ligne.statut == "ECHEC" and ligne.tentatives == 5 and ligne.corps == "Corps secret"


def test_une_erreur_n_arrete_pas_le_lot():
    deposer(3)
    vrai_send = __import__("django.core.mail", fromlist=["send_mail"]).send_mail

    def capricieux(sujet, *args, **kwargs):
        if sujet == "Sujet 1":
            raise OSError("refusé")
        return vrai_send(sujet, *args, **kwargs)

    with mock.patch("django.core.mail.send_mail", side_effect=capricieux):
        envoyes, _, restants = courrier.traiter_la_file()
    assert envoyes == 2 and restants == 1


@pytest.mark.django_db(transaction=True)
def test_une_ligne_verrouillee_est_ignoree():
    """Deux passages qui se chevauchent: le second ne prend pas l'e-mail déjà pris par le premier."""
    from django.db import connection, transaction

    deposer()
    with transaction.atomic():
        EmailEnFile.objects.select_for_update().get()  # le « premier passage » tient la ligne
        # le second passage, sur une autre connexion, doit la sauter
        import threading

        resultat = []

        def second_passage():
            try:
                resultat.append(courrier.traiter_la_file())
            finally:
                connection.close()

        t = threading.Thread(target=second_passage)
        t.start()
        t.join()
    assert resultat == [(0, 0, 1)]
    assert mail.outbox == []


def test_la_purge_supprime_les_lignes_echues_et_epargne_les_en_attente():
    ancien = timezone.now() - timedelta(days=200)
    deposer(3)
    envoye, echec, attente = EmailEnFile.objects.order_by("id")
    EmailEnFile.objects.filter(pk=envoye.pk).update(statut="ENVOYE", cree_le=ancien)
    EmailEnFile.objects.filter(pk=echec.pk).update(statut="ECHEC", cree_le=ancien)
    EmailEnFile.objects.filter(pk=attente.pk).update(cree_le=ancien)
    comptes = retention.purger(dry_run=True)
    assert comptes["courrier_envoye"] == 1 and comptes["courrier_echec"] == 1
    assert EmailEnFile.objects.count() == 3
    retention.purger()
    assert list(EmailEnFile.objects.values_list("pk", flat=True)) == [attente.pk]


def test_la_purge_respecte_les_durees_des_parametres():
    deposer(2)
    recent, vieux = EmailEnFile.objects.order_by("id")
    EmailEnFile.objects.filter(pk=recent.pk).update(statut="ENVOYE", cree_le=timezone.now() - timedelta(days=10))
    EmailEnFile.objects.filter(pk=vieux.pk).update(statut="ENVOYE", cree_le=timezone.now() - timedelta(days=31))
    retention.purger()
    assert list(EmailEnFile.objects.values_list("pk", flat=True)) == [recent.pk]


def test_aucun_envoi_direct_hors_du_service_courrier():
    """Tout e-mail passe par `amee.courrier.envoyer` (sauf la lettre d'information, qui suit ses abonnés)."""
    import re
    from pathlib import Path

    racine = Path(__file__).resolve().parent.parent
    autorises = {
        "amee/courrier.py", "amee/mailing.py",            # le service et son envoi direct
        "web_public/newsletter.py",                        # circuit propre de la lettre d'information
        "courrier/tests.py",
        "backoffice/management/commands/tester_email.py",  # valide le SMTP réel, hors file, sur demande de l'opérateur
    }
    motif = re.compile(r"send_mail_logged|(?<!def )send_mail\(|EmailMessage|EmailMultiAlternatives|\.send\(|mail_admins|mail_managers")
    fautifs = []
    for chemin in racine.rglob("*.py"):
        relatif = chemin.relative_to(racine).as_posix()
        if relatif.startswith((".venv", "venv", "node_modules")) or "/migrations/" in relatif or relatif in autorises:
            continue
        if re.search(r"(^|/)(tests?|test_[^/]*|[^/]*_tests?|conftest)\.py$", relatif):
            continue
        if motif.search(chemin.read_text(encoding="utf-8")):
            fautifs.append(relatif)
    assert not fautifs, f"Envoi direct d'e-mail hors de amee/courrier.py : {fautifs}"


# --- Page du back-office -----------------------------------------------------------------

@pytest.fixture
def superadmin(db):
    from django.contrib.auth import get_user_model

    return get_user_model().objects.create_user(email="sa@test.ml", password="x", role="SUPERADMIN")


def _en_echec():
    deposer()
    EmailEnFile.objects.update(statut="ECHEC", tentatives=5, derniere_erreur="OSError: SMTP")
    return EmailEnFile.objects.get()


def test_la_page_de_la_file_est_ouverte_au_bureau_et_fermee_aux_autres(client, superadmin):
    from django.contrib.auth import get_user_model
    from django.urls import reverse

    bureau = get_user_model().objects.create_user(email="b@test.ml", password="x", role="BUREAU")
    compta = get_user_model().objects.create_user(email="c@test.ml", password="x", role="COMPTA")
    client.force_login(compta)
    assert client.get(reverse("bo_courrier")).status_code == 403
    client.force_login(bureau)
    assert client.get(reverse("bo_courrier")).status_code == 200
    client.force_login(superadmin)
    assert client.get(reverse("bo_courrier")).status_code == 200


def test_la_page_montre_les_echecs_sans_le_contenu(client, superadmin):
    from django.urls import reverse

    _en_echec()
    client.force_login(superadmin)
    page = client.get(reverse("bo_courrier")).content.decode()
    assert "u0@test.ml" in page and "OSError: SMTP" in page and "Corps secret" not in page


def test_remettre_en_file_puis_envoi(client, superadmin):
    from django.urls import reverse

    ligne = _en_echec()
    client.force_login(superadmin)
    client.post(reverse("bo_courrier_action", args=[ligne.pk]), {"action": "remettre"})
    call_command("envoyer_courrier_en_file")
    assert len(mail.outbox) == 1 and EmailEnFile.objects.get().statut == "ENVOYE"


def test_abandonner_retire_l_email(client, superadmin):
    from django.urls import reverse

    ligne = _en_echec()
    client.force_login(superadmin)
    client.post(reverse("bo_courrier_action", args=[ligne.pk]), {"action": "abandonner"})
    assert EmailEnFile.objects.count() == 0 and mail.outbox == []


def test_alerte_du_tableau_de_bord_en_cas_d_echec(client, superadmin):
    from django.urls import reverse

    client.force_login(superadmin)
    assert "pas pu être envoyé" not in client.get(reverse("bo_dashboard")).content.decode()
    _en_echec()
    assert "pas pu être envoyé" in client.get(reverse("bo_dashboard")).content.decode()
