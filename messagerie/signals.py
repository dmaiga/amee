from django.db.models.signals import post_delete
from django.dispatch import receiver

from messagerie.models import Message


@receiver(post_delete, sender=Message)
def supprimer_piece_jointe(sender, instance, **kwargs):
    """Une pièce jointe supprimée de la base (purge, suppression de compte) ne doit pas rester sur le disque."""
    if instance.fichier:
        instance.fichier.storage.delete(instance.fichier.name)
