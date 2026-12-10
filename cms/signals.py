"""Après l'envoi d'une image, ses miniatures se préparent en arrière-plan."""
from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from amee.thumbnails import preparer_miniatures

from .models import Article, Gallery, Photo

CHAMPS = {Article: "image", Gallery: "cover_image", Photo: "image"}


@receiver(post_save, sender=Article)
@receiver(post_save, sender=Gallery)
@receiver(post_save, sender=Photo)
def preparer_les_miniatures(sender, instance, **kwargs):
    image = getattr(instance, CHAMPS[sender])
    if image:
        transaction.on_commit(lambda: preparer_miniatures(image))
