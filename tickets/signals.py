from django.db.models.signals import post_delete
from django.dispatch import receiver

from tickets.models import TicketMessage


@receiver(post_delete, sender=TicketMessage)
def supprimer_piece_jointe(sender, instance, **kwargs):
    """Une pièce jointe de ticket supprimée de la base (purge des tickets résolus) ne doit pas rester sur le disque."""
    if instance.fichier:
        instance.fichier.storage.delete(instance.fichier.name)
