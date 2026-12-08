"""Aide pour les tests: les e-mails différés ne partent qu'au passage de la commande."""
from django.core.management import call_command


def vider_la_file():
    """Fait partir tous les e-mails en attente (plusieurs passages si la file dépasse un lot)."""
    from courrier.models import EmailEnFile

    while EmailEnFile.objects.filter(statut="EN_ATTENTE").exists():
        avant = EmailEnFile.objects.filter(statut="EN_ATTENTE").count()
        call_command("envoyer_courrier_en_file", "--lot", "1000", verbosity=0)
        if EmailEnFile.objects.filter(statut="EN_ATTENTE").count() >= avant:
            break
