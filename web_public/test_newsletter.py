"""Lettre d'information: double confirmation, désabonnement, envoi par édition, suivi du Bureau."""
import re
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from accounts.models import Tentative, User
from cms.models import Article, Opportunity
from web_public import newsletter
from web_public.models import AbonneNewsletter, EditionNewsletter, EnvoiNewsletter

pytestmark = pytest.mark.django_db


def _s_abonner(client, antiabus, email="lecteur@exemple.ml", **extra):
    return client.post(reverse("newsletter_abonner"), {"email": email, "retour": reverse("publications"), **antiabus, **extra}, follow=True)


def _abonne_confirme(email="lecteur@exemple.ml"):
    return AbonneNewsletter.objects.create(email=email, statut="CONFIRME", confirme_le=timezone.now())


def _lien(mail, fragment):
    return re.search(rf"https?://[^/\s]+(/web/newsletter/{fragment}/[^\s]+)", mail.body).group(1)


# ---------- Abonnement ----------

def test_le_bloc_est_un_vrai_formulaire_sur_publications_et_article(client):
    a = Article.objects.create(titre="Un article", type="COMMUNIQUE", contenu="texte", publie=True)
    for url in (reverse("publications"), reverse("pub_article_detail", args=[a.slug])):
        html = client.get(url).content.decode()
        assert f'action="{reverse("newsletter_abonner")}"' in html and 'name="antiabus_jeton"' in html
        assert "Restez informé" in html and "data-newsletter-pending" not in html


def test_abonnement_envoie_une_confirmation_et_n_active_rien(client, antiabus, mailoutbox):
    reponse = _s_abonner(client, antiabus)
    assert "email de confirmation" in reponse.content.decode()
    abonne = AbonneNewsletter.objects.get()
    assert abonne.statut == "EN_ATTENTE" and abonne.consentement_le
    assert len(mailoutbox) == 1 and mailoutbox[0].to == ["lecteur@exemple.ml"]
    assert abonne.jeton in mailoutbox[0].body


def test_la_confirmation_active_l_abonnement(client, antiabus, mailoutbox):
    _s_abonner(client, antiabus)
    lien = _lien(mailoutbox[0], "confirmer")
    page = client.get(lien)
    assert page.status_code == 200 and "Merci, c" in page.content.decode()
    abonne = AbonneNewsletter.objects.get()
    assert abonne.statut == "CONFIRME" and abonne.confirme_le
    assert client.get(lien).status_code == 200  # idempotent


def test_lien_de_confirmation_inconnu(client):
    assert client.get(reverse("newsletter_confirmer", args=["inconnu"])).status_code == 404


def test_meme_reponse_pour_un_abonne_existant_sans_nouvel_email(client, antiabus, mailoutbox):
    _abonne_confirme()
    reponse = _s_abonner(client, antiabus)
    assert "email de confirmation" in reponse.content.decode()
    assert mailoutbox == [] and AbonneNewsletter.objects.count() == 1


def test_pas_de_renvoi_de_confirmation_en_rafale(client, mailoutbox):
    from amee import antiabus as module

    for _ in range(3):
        client.post(reverse("newsletter_abonner"), {"email": "lecteur@exemple.ml", "antiabus_jeton": module.jeton_formulaire()})
    assert len(mailoutbox) == 1


def test_adresse_invalide_refusee(client, antiabus, mailoutbox):
    reponse = _s_abonner(client, antiabus, email="pas-un-email")
    assert "adresse email valide" in reponse.content.decode()
    assert not AbonneNewsletter.objects.exists() and mailoutbox == []


def test_les_robots_sont_ecartes_sans_email_ni_trace(client, antiabus, mailoutbox):
    for extra in ({"site_web_url": "http://spam.example"}, {"antiabus_jeton": "faux"}):
        reponse = _s_abonner(client, antiabus, **extra)
        assert "email de confirmation" in reponse.content.decode()  # même réponse
    assert not AbonneNewsletter.objects.exists() and mailoutbox == []


def test_limite_par_adresse_ip(client, mailoutbox, settings):
    from amee import antiabus as module

    settings.ANTIABUS_MAX_PAR_IP_HEURE = 2
    for i in range(4):
        client.post(reverse("newsletter_abonner"), {"email": f"l{i}@exemple.ml", "antiabus_jeton": module.jeton_formulaire()})
    assert AbonneNewsletter.objects.count() == 2


def test_la_redirection_externe_est_ignoree(client, antiabus):
    reponse = client.post(reverse("newsletter_abonner"), {"email": "a@exemple.ml", "retour": "https://evil.example/", **antiabus})
    assert reponse.status_code == 302 and "evil.example" not in reponse.url


# ---------- Désabonnement ----------

def test_desabonnement_demande_une_confirmation_puis_s_applique(client):
    abonne = _abonne_confirme()
    url = reverse("newsletter_desabonner", args=[abonne.jeton])
    page = client.get(url)  # un simple clic sur le lien ne modifie rien
    assert page.status_code == 200 and "Confirmer le désabonnement" in page.content.decode()
    abonne.refresh_from_db()
    assert abonne.statut == "CONFIRME"

    client.post(url)
    abonne.refresh_from_db()
    assert abonne.statut == "DESABONNE" and abonne.desabonne_le


def test_desabonnement_en_un_clic_des_messageries(client):
    abonne = _abonne_confirme()
    from django.test import Client

    reponse = Client(enforce_csrf_checks=True).post(
        reverse("newsletter_desabonner", args=[abonne.jeton]), {"List-Unsubscribe": "One-Click"})
    assert reponse.status_code == 200
    abonne.refresh_from_db()
    assert abonne.statut == "DESABONNE"


def test_se_reabonner_apres_un_desabonnement_exige_une_nouvelle_confirmation(client, antiabus, mailoutbox):
    abonne = _abonne_confirme()
    newsletter.desabonner(abonne.jeton)
    _s_abonner(client, antiabus)
    abonne.refresh_from_db()
    assert abonne.statut == "EN_ATTENTE" and len(mailoutbox) == 1


# ---------- Envoi ----------

def _publier(titre="Nouvel article", jours=1, **extra):
    return Article.objects.create(titre=titre, type="ACTUALITE", contenu="x", publie=True,
                                  date_publication=timezone.now() - timedelta(days=jours), **extra)


def test_aucun_envoi_s_il_n_y_a_rien_de_nouveau(mailoutbox):
    _abonne_confirme()
    call_command("envoyer_newsletter")
    assert mailoutbox == [] and not EditionNewsletter.objects.exists()


def test_l_edition_resume_les_publications_et_ne_vise_que_les_abonnes_confirmes(mailoutbox):
    _publier("ARTICLE-DU-MOIS")
    Opportunity.objects.create(titre="OFFRE-OUVERTE", type="EMPLOI", description="d", publie=True, reserve_aux_membres=False)
    Opportunity.objects.create(titre="OFFRE-RESERVEE", type="EMPLOI", description="d", publie=True, reserve_aux_membres=True)
    _abonne_confirme("a@exemple.ml")
    _abonne_confirme("b@exemple.ml")
    AbonneNewsletter.objects.create(email="attente@exemple.ml")
    desabonne = AbonneNewsletter.objects.create(email="parti@exemple.ml", statut="DESABONNE")

    call_command("envoyer_newsletter")

    assert sorted(m.to[0] for m in mailoutbox) == ["a@exemple.ml", "b@exemple.ml"]
    corps = mailoutbox[0].body
    assert "ARTICLE-DU-MOIS" in corps and "OFFRE-OUVERTE" in corps and "OFFRE-RESERVEE" not in corps
    assert "Se désabonner" in corps
    assert mailoutbox[0].extra_headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert "/web/newsletter/desinscription/" in mailoutbox[0].extra_headers["List-Unsubscribe"]
    assert EditionNewsletter.objects.get().terminee_le
    assert not EnvoiNewsletter.objects.filter(abonne=desabonne).exists()


def test_chaque_abonne_a_son_propre_lien_de_desabonnement(mailoutbox):
    _publier()
    a, b = _abonne_confirme("a@exemple.ml"), _abonne_confirme("b@exemple.ml")
    call_command("envoyer_newsletter")
    liens = {m.to[0]: m.extra_headers["List-Unsubscribe"] for m in mailoutbox}
    assert a.jeton in liens["a@exemple.ml"] and b.jeton in liens["b@exemple.ml"]


def test_envoi_par_lots_et_reprise_sans_doublon(mailoutbox):
    _publier()
    for i in range(5):
        _abonne_confirme(f"l{i}@exemple.ml")

    call_command("envoyer_newsletter", "--lot", "2")
    assert len(mailoutbox) == 2 and EditionNewsletter.objects.get().terminee_le is None

    call_command("envoyer_newsletter", "--lot", "2")
    call_command("envoyer_newsletter", "--lot", "2")
    assert len(mailoutbox) == 5 and len({m.to[0] for m in mailoutbox}) == 5  # personne en double
    assert EditionNewsletter.objects.get().terminee_le

    call_command("envoyer_newsletter")  # rien de nouveau depuis cette édition
    assert len(mailoutbox) == 5


def test_une_panne_n_interrompt_pas_l_envoi_et_reprend_ensuite(mailoutbox, monkeypatch):
    from django.core.mail import EmailMessage

    _publier()
    _abonne_confirme("a@exemple.ml")
    _abonne_confirme("b@exemple.ml")
    envoyer = EmailMessage.send

    def capricieux(self, fail_silently=False):
        if self.to == ["a@exemple.ml"]:
            raise OSError("SMTP indisponible")
        return envoyer(self, fail_silently)

    monkeypatch.setattr(EmailMessage, "send", capricieux)
    call_command("envoyer_newsletter")
    assert [m.to[0] for m in mailoutbox] == ["b@exemple.ml"]
    assert EditionNewsletter.objects.get().terminee_le is None  # a reçoit au prochain passage

    monkeypatch.setattr(EmailMessage, "send", envoyer)
    call_command("envoyer_newsletter")
    assert sorted(m.to[0] for m in mailoutbox) == ["a@exemple.ml", "b@exemple.ml"]


def test_dry_run_n_envoie_rien(mailoutbox, capsys):
    _publier("ARTICLE-DU-MOIS")
    _abonne_confirme()
    call_command("envoyer_newsletter", "--dry-run")
    assert mailoutbox == [] and not EditionNewsletter.objects.exists()
    assert "ARTICLE-DU-MOIS" in capsys.readouterr().out


def test_la_deuxieme_edition_ne_reprend_pas_les_publications_deja_envoyees(mailoutbox):
    _publier("ANCIEN", jours=3)
    _abonne_confirme()
    call_command("envoyer_newsletter")
    mailoutbox.clear()
    _publier("RECENT", jours=0)
    call_command("envoyer_newsletter")
    assert len(mailoutbox) == 1 and "RECENT" in mailoutbox[0].body and "ANCIEN" not in mailoutbox[0].body


# ---------- Purge et suivi du Bureau ----------

def test_la_purge_supprime_les_abonnements_jamais_confirmes():
    ancien = AbonneNewsletter.objects.create(email="vieux@exemple.ml")
    AbonneNewsletter.objects.filter(pk=ancien.pk).update(cree_le=timezone.now() - timedelta(days=30))
    recent = AbonneNewsletter.objects.create(email="recent@exemple.ml")
    confirme = _abonne_confirme("ok@exemple.ml")
    AbonneNewsletter.objects.filter(pk=confirme.pk).update(cree_le=timezone.now() - timedelta(days=300))

    call_command("purger_inscriptions")
    assert set(AbonneNewsletter.objects.values_list("email", flat=True)) == {"recent@exemple.ml", "ok@exemple.ml"}


def test_le_bureau_gere_les_abonnes(client):
    bureau = User.objects.create_user(email="bureau@test.ml", password="x", role="BUREAU")
    abonne = _abonne_confirme()
    client.force_login(bureau)

    assert abonne.email in client.get(reverse("bo_newsletter")).content.decode()
    export = client.get(reverse("bo_newsletter_export"))
    assert export["Content-Type"].startswith("text/csv") and abonne.email in export.content.decode("utf-8-sig")

    client.post(reverse("bo_newsletter_action", args=[abonne.pk]), {"action": "desabonner"})
    abonne.refresh_from_db()
    assert abonne.statut == "DESABONNE"

    client.post(reverse("bo_newsletter_action", args=[abonne.pk]), {"action": "supprimer"})
    assert not AbonneNewsletter.objects.exists()


def test_gestion_reservee_au_bureau(client):
    client.force_login(User.objects.create_user(email="c@test.ml", password="x", role="CLIENT"))
    for nom in ("bo_newsletter", "bo_newsletter_export"):
        assert client.get(reverse(nom)).status_code == 403
    assert client.post(reverse("bo_newsletter_action", args=[1]), {"action": "supprimer"}).status_code == 403


def test_l_export_ne_contient_que_les_abonnes_confirmes(client):
    bureau = User.objects.create_user(email="bureau2@test.ml", password="x", role="BUREAU")
    _abonne_confirme("ok@exemple.ml")
    AbonneNewsletter.objects.create(email="attente@exemple.ml")
    client.force_login(bureau)
    contenu = client.get(reverse("bo_newsletter_export")).content.decode("utf-8-sig")
    assert "ok@exemple.ml" in contenu and "attente@exemple.ml" not in contenu
