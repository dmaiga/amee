from django.db.models import FileField
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model

from roster.models import ConsultantProfile

User = get_user_model()


@receiver(post_save, sender=User)
def sync_consultant_availability(sender, instance, **kwargs):

    # seulement consultants
    if instance.role != "CONSULTANT":
        return

    try:
        profil = instance.profil_roster
    except ConsultantProfile.DoesNotExist:
        return

    # 🔥 suspension automatique
    if instance.statut_qualite in ["SUSPENDU", "BANNI"]:
        if profil.est_disponible:
            profil.est_disponible = False
            profil.save(update_fields=["est_disponible"])


@receiver(post_delete, sender=User)
def supprimer_fichiers_du_compte(sender, instance, **kwargs):
    """Django ne supprime jamais seul les fichiers d'un modèle effacé (photo, etc.):
    sans ce nettoyage, ils restent orphelins sur le disque, y compris des pièces
    sensibles, par exemple quand `purger_inscriptions` efface un compte abandonné."""
    for field in instance._meta.fields:
        if isinstance(field, FileField):
            fichier = getattr(instance, field.attname)
            if fichier:
                fichier.storage.delete(fichier.name)
