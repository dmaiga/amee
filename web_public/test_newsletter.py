"""Lettre d'information: abonnement immédiat, désabonnement, envoi par édition, suivi du Bureau."""
import re
from datetime import timedelta

import pytest
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from cms.models import Article, Opportunity
from web_public import newsletter
from web_public.models import AbonneNewsletter, EditionNewsletter, EnvoiNewsletter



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


def test_abonnement_immediat_sans_email_de_confirmation(client, antiabus, mailoutbox):
    reponse = _s_abonner(client, antiabus)
    assert "votre adresse est enregistrée" in reponse.content.decode()
    abonne = AbonneNewsletter.objects.get()
    assert abonne.statut == "CONFIRME" and abonne.consentement_le and abonne.confirme_le
    assert mailoutbox == []   # aucun e-mail de confirmation


def test_le_formulaire_n_annonce_plus_de_confirmation(client):
    html = client.get(reverse("publications")).content.decode()
    assert "email de confirmation" not in html and "newsletter__form" in html


def test_un_ancien_lien_de_confirmation_fonctionne_encore(client):
    ancien = AbonneNewsletter.objects.create(email="ancien@exemple.ml")   # demande jamais confirmée
    assert client.get(reverse("newsletter_confirmer", args=[ancien.jeton])).status_code == 200
    ancien.refresh_from_db()
    assert ancien.statut == "CONFIRME"


def test_lien_de_confirmation_inconnu(client):
    assert client.get(reverse("newsletter_confirmer", args=["inconnu"])).status_code == 404


def test_meme_reponse_pour_un_abonne_existant_sans_doublon(client, antiabus, mailoutbox):
    _abonne_confirme()
    reponse = _s_abonner(client, antiabus)
    assert "votre adresse est enregistrée" in reponse.content.decode()
    assert mailoutbox == [] and AbonneNewsletter.objects.count() == 1


def test_adresse_invalide_refusee(client, antiabus, mailoutbox):
    reponse = _s_abonner(client, antiabus, email="pas-un-email")
    assert "adresse email valide" in reponse.content.decode()
    assert not AbonneNewsletter.objects.exists() and mailoutbox == []


def test_les_robots_sont_ecartes_sans_email_ni_trace(client, antiabus, mailoutbox):
    for extra in ({"site_web_url": "http://spam.example"}, {"antiabus_jeton": "faux"}):
        reponse = _s_abonner(client, antiabus, **extra)
        assert "votre adresse est enregistrée" in reponse.content.decode()  # même réponse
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


def test_se_reabonner_apres_un_desabonnement_remet_l_abonnement_tout_de_suite(client, antiabus, mailoutbox):
    abonne = _abonne_confirme()
    newsletter.desabonner(abonne.jeton)
    _s_abonner(client, antiabus)
    abonne.refresh_from_db()
    assert abonne.statut == "CONFIRME" and abonne.desabonne_le is None and mailoutbox == []


# ---------- Envoi des nouveautés ----------

DEPART = timezone.make_aware(timezone.datetime(2026, 12, 15))


@pytest.fixture(autouse=True)
def depart_et_regroupement(settings):
    settings.NEWSLETTER_A_PARTIR_DU = "2026-12-15"
    settings.NEWSLETTER_DELAI_REGROUPEMENT_MIN = 30
    settings.NEWSLETTER_ATTENTE_MAX_H = 4


def _publier(titre="Nouvel article", minutes=60, date=None, **extra):
    """Article publié il y a `minutes` minutes (assez ancien pour avoir passé le délai de regroupement)."""
    return Article.objects.create(titre=titre, type="ACTUALITE", contenu="Le contenu de l'article.", publie=True,
                                  date_publication=date or timezone.now() - timedelta(minutes=minutes), **extra)


@pytest.fixture
def apres_le_depart(settings):
    """Horloge fixée après le 15/12/2026 : les publications de test sont datées d'après le jour de départ."""
    import datetime as dt
    from unittest import mock

    avec = mock.patch("django.utils.timezone.now", return_value=timezone.make_aware(dt.datetime(2026, 12, 20, 12, 0)))
    avec.start()
    yield
    avec.stop()


pytestmark = [pytest.mark.django_db, pytest.mark.usefixtures("apres_le_depart")]


def test_aucun_envoi_s_il_n_y_a_rien_de_nouveau(mailoutbox):
    _abonne_confirme()
    call_command("envoyer_newsletter")
    assert mailoutbox == [] and not EditionNewsletter.objects.exists()


def test_une_nouvelle_publication_est_annoncee_aux_abonnes_confirmes_seulement(mailoutbox):
    article = _publier("ArticleDuMois")
    Opportunity.objects.create(titre="OffreOuverte", type="EMPLOI", description="d", publie=True, reserve_aux_membres=False)
    Opportunity.objects.create(titre="OffreReservee", type="EMPLOI", description="d", publie=True, reserve_aux_membres=True)
    Opportunity.objects.filter(titre__startswith="Offre").update(cree_le=timezone.now() - timedelta(hours=2))
    _abonne_confirme("a@exemple.ml")
    _abonne_confirme("b@exemple.ml")
    AbonneNewsletter.objects.create(email="attente@exemple.ml")
    desabonne = AbonneNewsletter.objects.create(email="parti@exemple.ml", statut="DESABONNE")

    call_command("envoyer_newsletter")

    assert sorted(m.to[0] for m in mailoutbox) == ["a@exemple.ml", "b@exemple.ml"]
    texte = mailoutbox[0].body
    assert "ArticleDuMois" in texte and "OffreOuverte" in texte and "OffreReservee" not in texte
    assert "Se désabonner" in texte
    assert mailoutbox[0].extra_headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert "/web/newsletter/desinscription/" in mailoutbox[0].extra_headers["List-Unsubscribe"]
    assert EditionNewsletter.objects.get().terminee_le
    assert not EnvoiNewsletter.objects.filter(abonne=desabonne).exists()
    article.refresh_from_db()
    assert article.newsletter_le   # la publication est marquée « annoncée »


def test_l_email_montre_des_liens_cliquables_et_non_des_adresses_brutes(mailoutbox):
    _publier("ArticleDuMois")
    _abonne_confirme()
    call_command("envoyer_newsletter")
    mail = mailoutbox[0]
    html = mail.alternatives[0][0]
    assert mail.alternatives[0][1] == "text/html"
    assert '<a href="http' in html and "ArticleDuMois</a>" in html and "Lire la suite" in html and "Se désabonner</a>" in html
    # l'adresse longue n'est pas affichée comme texte dans la version HTML : elle ne sert que de lien
    assert ">http" not in html


def test_une_publication_d_avant_le_jour_de_depart_n_est_jamais_annoncee(mailoutbox):
    _publier("TropAncien", date=timezone.make_aware(timezone.datetime(2026, 12, 14, 23, 0)))
    _abonne_confirme()
    call_command("envoyer_newsletter")
    assert mailoutbox == [] and not EditionNewsletter.objects.exists()


def test_la_date_de_depart_se_regle(mailoutbox, settings):
    _publier("Publication")
    _abonne_confirme()
    settings.NEWSLETTER_A_PARTIR_DU = "2026-12-31"
    call_command("envoyer_newsletter")
    assert mailoutbox == []


def test_on_attend_le_delai_de_regroupement_puis_une_seule_edition_pour_plusieurs_publications(mailoutbox):
    _publier("Premier", minutes=5)
    _publier("Second", minutes=3)
    _abonne_confirme()
    call_command("envoyer_newsletter")
    assert mailoutbox == []          # la plus récente date de 3 minutes : on laisse le temps de regrouper
    Article.objects.update(date_publication=timezone.now() - timedelta(minutes=45))
    call_command("envoyer_newsletter")
    assert len(mailoutbox) == 1 and "Premier" in mailoutbox[0].body and "Second" in mailoutbox[0].body


def test_une_publication_qui_attend_trop_longtemps_part_malgre_les_nouvelles(mailoutbox):
    _publier("Ancienne", minutes=300)
    _publier("TouteFraiche", minutes=2)
    _abonne_confirme()
    call_command("envoyer_newsletter")
    assert len(mailoutbox) == 1


def test_un_contenu_retire_pendant_l_attente_n_est_pas_annonce(mailoutbox):
    article = _publier("Retiré", minutes=5)
    _abonne_confirme()
    call_command("envoyer_newsletter")
    Article.objects.filter(pk=article.pk).update(publie=False, date_publication=timezone.now() - timedelta(minutes=60))
    call_command("envoyer_newsletter")
    assert mailoutbox == []


def test_une_publication_n_est_annoncee_qu_une_fois(mailoutbox):
    _publier("Une seule fois")
    _abonne_confirme()
    call_command("envoyer_newsletter")
    call_command("envoyer_newsletter")
    assert len(mailoutbox) == 1
    mailoutbox.clear()
    _publier("Nouvelle", minutes=40)
    call_command("envoyer_newsletter")
    assert len(mailoutbox) == 1 and "Nouvelle" in mailoutbox[0].body and "Une seule fois" not in mailoutbox[0].body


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

    call_command("envoyer_newsletter")  # rien de nouveau : la publication est déjà annoncée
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


def test_dry_run_n_envoie_rien_et_ne_marque_rien(mailoutbox, capsys):
    article = _publier("ArticleDuMois")
    _abonne_confirme()
    call_command("envoyer_newsletter", "--dry-run")
    assert mailoutbox == [] and not EditionNewsletter.objects.exists()
    assert "ArticleDuMois" in capsys.readouterr().out
    article.refresh_from_db()
    assert article.newsletter_le is None


# ---------- Mise en avant d'un contenu choisi par le Bureau ----------

def _bureau(client, email="bureau-avant@test.ml"):
    bureau = User.objects.create_user(email=email, password="x", role="BUREAU")
    client.force_login(bureau)
    return bureau


def _creer_mise_en_avant(client, article=None, **extra):
    donnees = {"sujet": "Le colloque du 15 décembre", "introduction": "Un rappel à ne pas manquer.", **extra}
    if article:
        donnees["contenus"] = [f"article:{article.pk}"]
    reponse = client.post(reverse("bo_mise_en_avant_create"), donnees)
    assert reponse.status_code == 302, reponse.content.decode()[:600]
    return EditionNewsletter.objects.get(origine="MANUELLE")


def test_on_peut_mettre_en_avant_un_article_ancien(client, mailoutbox):
    _bureau(client)
    _abonne_confirme()
    ancien = _publier("Programme du colloque", date=timezone.make_aware(timezone.datetime(2026, 3, 2)))
    edition = _creer_mise_en_avant(client, ancien)
    assert edition.etat == "BROUILLON" and "Programme du colloque" in edition.corps
    assert ancien.slug in edition.corps
    call_command("envoyer_newsletter")
    assert mailoutbox == []      # un brouillon n'est jamais envoyé
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "envoyer"})
    assert len(mailoutbox) == 1 and "Programme du colloque" in mailoutbox[0].alternatives[0][0]
    assert "Un rappel à ne pas manquer" in mailoutbox[0].alternatives[0][0]


def test_la_fiche_d_un_contenu_propose_la_mise_en_avant_avec_le_contenu_deja_coche(client):
    _bureau(client)
    ancien = _publier("Vieux contenu", date=timezone.make_aware(timezone.datetime(2024, 1, 5)), minutes=0)
    page = client.get(reverse("bo_mise_en_avant_create") + f"?article={ancien.pk}").content.decode()
    assert "Vieux contenu" in page and f'value="article:{ancien.pk}"' in page and "checked" in page
    detail = client.get(reverse("bo_article_detail", args=[ancien.pk])).content.decode()
    assert "Mettre en avant dans la newsletter" in detail


def test_une_mise_en_avant_marque_le_contenu_annonce_et_ne_l_annonce_plus_en_nouveautes(client, mailoutbox):
    _bureau(client)
    _abonne_confirme()
    article = _publier("NouveauMaisMisEnAvant", minutes=5)   # pas encore passé le délai de regroupement
    edition = _creer_mise_en_avant(client, article)
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "envoyer"})
    assert len(mailoutbox) == 1
    Article.objects.filter(pk=article.pk).update(date_publication=timezone.now() - timedelta(minutes=90))
    call_command("envoyer_newsletter")
    assert len(mailoutbox) == 1    # pas de seconde annonce du même contenu


def test_le_test_part_a_la_seule_personne_connectee(client, mailoutbox):
    bureau = _bureau(client)
    _abonne_confirme("abonne@exemple.ml")
    edition = _creer_mise_en_avant(client, _publier("Test"))
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "test"})
    assert len(mailoutbox) == 1 and mailoutbox[0].to == [bureau.email] and mailoutbox[0].subject.startswith("[TEST]")
    assert not edition.envois.exists() and edition.etat == "BROUILLON"


def test_lancer_envoie_un_premier_lot_puis_la_commande_termine(client, mailoutbox):
    _bureau(client)
    for i in range(30):
        _abonne_confirme(f"a{i}@exemple.ml")
    edition = _creer_mise_en_avant(client, _publier("Mis en avant"))
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "envoyer"})
    edition.refresh_from_db()
    assert edition.etat == "EN_COURS" and edition.envois.count() == 25 and len(mailoutbox) == 25
    call_command("envoyer_newsletter")
    edition.refresh_from_db()
    assert edition.envois.count() == 30 and edition.etat == "TERMINEE" and len(mailoutbox) == 30
    # un envoi lancé ne se relance pas et ne se supprime pas
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "envoyer"})
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "supprimer"})
    assert len(mailoutbox) == 30 and EditionNewsletter.objects.filter(pk=edition.pk).exists()


def test_un_envoi_en_cours_passe_avant_les_nouveautes(client, mailoutbox):
    _bureau(client)
    _abonne_confirme()
    _publier("NouveauteEnAttente")
    edition = _creer_mise_en_avant(client, _publier("Choisi", minutes=1))
    EditionNewsletter.objects.filter(pk=edition.pk).update(envoi_demande_le=timezone.now())
    call_command("envoyer_newsletter")
    assert [m.subject for m in mailoutbox] == ["Le colloque du 15 décembre"]


def test_formulaire_exige_un_contenu_et_reste_reserve_au_bureau(client):
    _bureau(client)
    reponse = client.post(reverse("bo_mise_en_avant_create"), {"sujet": "Vide", "introduction": "texte"})
    assert reponse.status_code == 200 and "Cochez au moins un contenu" in reponse.content.decode()
    assert not EditionNewsletter.objects.exists()
    client.logout()
    client.force_login(User.objects.create_user(email="pourv@test.ml", password="x", role="POURVOYEUR"))
    assert client.get(reverse("bo_mise_en_avant_create")).status_code == 403
    assert client.post(reverse("bo_mise_en_avant_action", args=[1]), {"action": "envoyer"}).status_code == 403


def test_une_offre_reservee_aux_membres_ne_peut_pas_etre_mise_en_avant(client):
    _bureau(client)
    offre = Opportunity.objects.create(titre="Réservée", type="EMPLOI", description="d", publie=True, reserve_aux_membres=True)
    page = client.get(reverse("bo_mise_en_avant_create") + f"?offre={offre.pk}").content.decode()
    assert "Réservée" not in page


def test_un_brouillon_se_modifie_et_se_supprime(client):
    _bureau(client)
    article = _publier("Contenu")
    edition = _creer_mise_en_avant(client, article)
    client.post(reverse("bo_mise_en_avant_edit", args=[edition.pk]),
                {"sujet": "Nouvel objet", "introduction": "Autre texte", "contenus": [f"article:{article.pk}"]})
    edition.refresh_from_db()
    assert edition.sujet == "Nouvel objet" and "Autre texte" in edition.corps
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "supprimer"})
    assert not EditionNewsletter.objects.exists()


def test_les_statuts_de_la_liste_ne_parlent_plus_de_double_confirmation(client):
    _bureau(client)
    _abonne_confirme()
    AbonneNewsletter.objects.create(email="ancienne@exemple.ml")   # ancienne demande jamais confirmée
    page = client.get(reverse("bo_newsletter")).content.decode()
    assert "double confirmation" not in page and "Confirmé le" not in page and "En attente de confirmation" not in page
    assert "Ancienne demande" not in page and "ancienne@exemple.ml" not in page   # plus affichée du tout
    assert "Abonné" in page and "Désabonné" in page and "Mettre un contenu en avant" in page
    assert "envoyer_newsletter" not in page and "campagne" not in page.lower()   # pas de jargon dans les textes du Bureau


def test_un_desabonnement_du_bureau_s_annule_mais_pas_celui_de_la_personne(client):
    bureau = _bureau(client)
    par_erreur = _abonne_confirme("erreur@exemple.ml")
    lui_meme = _abonne_confirme("parti@exemple.ml")
    client.post(reverse("bo_newsletter_action", args=[par_erreur.pk]), {"action": "desabonner"})
    par_erreur.refresh_from_db()
    assert par_erreur.statut == "DESABONNE" and par_erreur.desabonne_par == bureau
    assert "Annuler le désabonnement" in client.get(reverse("bo_newsletter")).content.decode()
    client.post(reverse("bo_newsletter_action", args=[par_erreur.pk]), {"action": "reabonner"})
    par_erreur.refresh_from_db()
    assert par_erreur.statut == "CONFIRME" and par_erreur.desabonne_par is None and par_erreur.desabonne_le is None
    # la personne qui s'est désabonnée elle-même ne peut pas être réabonnée par le Bureau
    newsletter.desabonner(lui_meme.jeton)
    client.post(reverse("bo_newsletter_action", args=[lui_meme.pk]), {"action": "reabonner"})
    lui_meme.refresh_from_db()
    assert lui_meme.statut == "DESABONNE"
    assert "Annuler le désabonnement" not in client.get(reverse("bo_newsletter")).content.decode()


def test_la_mise_en_avant_range_les_contenus_en_accordeons_dans_l_ordre_demande(client):
    _bureau(client)
    page = client.get(reverse("bo_mise_en_avant_create")).content.decode()
    ordre = [page.index(f"{nom} <span class=\"badge") for nom in ("Actualités", "Albums photo", "Vidéos", "Ressources", "Opportunités")]
    assert ordre == sorted(ordre) and page.count('collapse collapse-arrow') == 5



# ---------- Purge et suivi du Bureau ----------

def test_la_purge_supprime_les_abonnements_jamais_confirmes():
    ancien = AbonneNewsletter.objects.create(email="vieux@exemple.ml")
    AbonneNewsletter.objects.filter(pk=ancien.pk).update(cree_le=timezone.now() - timedelta(days=30))
    AbonneNewsletter.objects.create(email="recent@exemple.ml")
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
    client.force_login(User.objects.create_user(email="c@test.ml", password="x", role="POURVOYEUR"))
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


def test_on_met_en_avant_tous_les_types_de_contenus_publics(client, mailoutbox):
    from cms.models import Gallery, Resource, Video

    _bureau(client)
    _abonne_confirme()
    article = _publier("UnArticle")
    offre = Opportunity.objects.create(titre="UneOffre", type="EMPLOI", description="d", publie=True, reserve_aux_membres=False)
    ressource = Resource.objects.create(titre="UnGuide", description="Un guide pratique", categorie="GUIDE", fichier="x.pdf",
                                        publie=True, reserve_aux_membres=False)
    galerie = Gallery.objects.create(title="UnAlbum", publie=True, description="Photos du colloque")
    video = Video.objects.create(titre="UneVideo", lien="https://youtu.be/dQw4w9WgXcQ", publie=True)
    page = client.get(reverse("bo_mise_en_avant_create")).content.decode()
    for famille in ("Actualités", "Opportunités", "Ressources", "Albums photo", "Vidéos"):
        assert famille in page
    valeurs = [f"article:{article.pk}", f"offre:{offre.pk}", f"ressource:{ressource.pk}", f"galerie:{galerie.pk}", f"video:{video.pk}"]
    reponse = client.post(reverse("bo_mise_en_avant_create"), {"sujet": "Tout", "introduction": "", "contenus": valeurs})
    assert reponse.status_code == 302
    edition = EditionNewsletter.objects.get()
    client.post(reverse("bo_mise_en_avant_action", args=[edition.pk]), {"action": "envoyer"})
    html = mailoutbox[0].alternatives[0][0]
    for titre in ("UnArticle", "UneOffre", "UnGuide", "UnAlbum", "UneVideo"):
        assert f"{titre}</a>" in html
    for type_ in ("Actualité", "Opportunité", "Ressource", "Album", "Vidéo"):
        assert type_ in html
    assert "/web/galeries/" in html and "youtu.be" in html and "/web/publications/ressources/" in html


def test_un_contenu_reserve_aux_membres_ou_non_publie_n_est_jamais_propose(client):
    from cms.models import Gallery, Resource

    _bureau(client)
    Resource.objects.create(titre="RessourceMembres", categorie="GUIDE", fichier="x.pdf", publie=True, reserve_aux_membres=True)
    Resource.objects.create(titre="RessourceBrouillon", categorie="GUIDE", fichier="y.pdf", publie=False, reserve_aux_membres=False)
    Gallery.objects.create(title="AlbumBrouillon", publie=False)
    page = client.get(reverse("bo_mise_en_avant_create")).content.decode()
    assert "RessourceMembres" not in page and "RessourceBrouillon" not in page and "AlbumBrouillon" not in page


def test_le_bouton_de_mise_en_avant_n_apparait_que_sur_un_contenu_publie_et_public(client):
    from cms.models import Gallery, Resource, Video

    _bureau(client)
    publie = _publier("Publié")
    brouillon = Article.objects.create(titre="Brouillon", type="ACTUALITE", contenu="x", publie=False)
    texte = "Mettre en avant dans la newsletter"
    assert texte in client.get(reverse("bo_article_detail", args=[publie.pk])).content.decode()
    assert texte not in client.get(reverse("bo_article_detail", args=[brouillon.pk])).content.decode()
    ressource = Resource.objects.create(titre="Guide", categorie="GUIDE", fichier="x.pdf", publie=True, reserve_aux_membres=False)
    reservee = Resource.objects.create(titre="Interne", categorie="GUIDE", fichier="y.pdf", publie=True, reserve_aux_membres=True)
    assert texte in client.get(reverse("bo_ressource_detail", args=[ressource.pk])).content.decode()
    assert texte not in client.get(reverse("bo_ressource_detail", args=[reservee.pk])).content.decode()
    galerie = Gallery.objects.create(title="Album", publie=True)
    assert texte in client.get(reverse("gallery_detail", args=[galerie.pk])).content.decode()
    video = Video.objects.create(titre="V", lien="https://youtu.be/dQw4w9WgXcQ", publie=True)
    assert f"?video={video.pk}" in client.get(reverse("bo_video_edit", args=[video.pk])).content.decode()
    page = client.get(reverse("bo_mise_en_avant_create") + f"?galerie={galerie.pk}").content.decode()
    assert f'value="galerie:{galerie.pk}"' in page and "checked" in page
