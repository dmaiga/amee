from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver

from interactions.emails import envoyer_demande_feedback, envoyer_mission_confirmee
from interactions.models import ContactRequest


@receiver(pre_save, sender=ContactRequest)
def memoriser_statut_precedent(sender, instance, **kwargs):
    """Les e-mails partent à l'entrée dans un statut, pas à chaque enregistrement qui le conserve."""
    precedent = None
    if instance.pk:
        precedent = ContactRequest.objects.filter(pk=instance.pk).values_list("statut", flat=True).first()
    instance._statut_precedent = precedent


def _vient_d_entrer_dans(instance, created, statut):
    return (
        not created and instance.statut == statut
        and getattr(instance, "_statut_precedent", None) not in (None, statut)
    )


@receiver(post_save, sender=ContactRequest)
def prevenir_mission_confirmee(sender, instance, created, **kwargs):
    if _vient_d_entrer_dans(instance, created, "MISSION_CONFIRME"):
        envoyer_mission_confirmee(instance)


@receiver(post_save, sender=ContactRequest)
def demander_feedback(sender, instance, created, **kwargs):
    if not _vient_d_entrer_dans(instance, created, "MISSION_TERMINEE"):
        return
    if hasattr(instance, "feedback") or instance.suivi_envoye:
        return
    if envoyer_demande_feedback(instance):
        ContactRequest.objects.filter(pk=instance.pk).update(suivi_envoye=True)
