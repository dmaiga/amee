import os
import time

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from amee import fichiers_orphelins

pytestmark = pytest.mark.django_db


def _vieillir(chemin, jours):
    t = time.time() - jours * 86400
    os.utime(chemin, (t, t))


def test_les_fichiers_orphelins_anciens_sont_supprimes_les_autres_gardes(settings, tmp_path):
    settings.PRIVATE_MEDIA_ROOT = tmp_path
    (tmp_path / "videos" / "tmp").mkdir(parents=True)
    (tmp_path / "tickets" / "pieces").mkdir(parents=True)
    vieux_tmp = tmp_path / "videos" / "tmp" / "a.mp4"
    recent_tmp = tmp_path / "videos" / "tmp" / "b.mp4"
    orphelin = tmp_path / "tickets" / "pieces" / "x.pdf"
    orphelin_recent = tmp_path / "tickets" / "pieces" / "y.pdf"
    for f in (vieux_tmp, recent_tmp, orphelin, orphelin_recent):
        f.write_bytes(b"x")
    _vieillir(vieux_tmp, 3)
    _vieillir(orphelin, 5)

    bilan = fichiers_orphelins.purger(dry_run=True)
    assert bilan["orphelins"] == 2 and vieux_tmp.exists()
    fichiers_orphelins.purger()
    assert not vieux_tmp.exists() and not orphelin.exists()
    assert recent_tmp.exists() and orphelin_recent.exists()


def test_la_piece_jointe_d_un_ticket_disparait_avec_le_ticket(settings, tmp_path):
    from accounts.models import User
    from tickets.models import Ticket, TicketMessage

    settings.PRIVATE_MEDIA_ROOT = tmp_path
    user = User.objects.create_user(email="u@test.ml", password="mdp-de-test-123", role="CONSULTANT")
    ticket = Ticket.objects.create(sujet="s", utilisateur=user, ouvert_par=user)
    message = TicketMessage(ticket=ticket, auteur=user, texte="t")
    message.fichier.save("p.pdf", SimpleUploadedFile("p.pdf", b"%PDF-1.4\n%%EOF"), save=False)
    message.save()
    chemin = tmp_path / message.fichier.name
    assert chemin.exists()
    ticket.delete()
    assert not chemin.exists()


def test_la_corbeille_est_videe_apres_30_jours_fichiers_compris(settings, tmp_path):
    from datetime import timedelta

    from django.utils import timezone

    from amee import retention
    from cms.models import Resource

    settings.PRIVATE_MEDIA_ROOT = tmp_path
    ancienne = Resource.objects.create(titre_fr="Ancienne", reserve_aux_membres=True)
    ancienne.fichier.save("doc.pdf", SimpleUploadedFile("doc.pdf", b"%PDF-1.4\n%%EOF"))
    recente = Resource.objects.create(titre_fr="Récente")
    chemin = tmp_path / ancienne.fichier.name
    assert chemin.exists()
    ancienne.supprimer()
    recente.supprimer()
    Resource.tous.filter(pk=ancienne.pk).update(supprime_le=timezone.now() - timedelta(days=31))
    Resource.tous.filter(pk=recente.pk).update(supprime_le=timezone.now() - timedelta(days=10))

    assert retention.purger(dry_run=True)["corbeille"] == 1
    retention.purger()
    assert not Resource.tous.filter(pk=ancienne.pk).exists() and not chemin.exists()
    assert Resource.tous.filter(pk=recente.pk).exists()
