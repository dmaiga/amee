from django import template
from django.urls import reverse

from messagerie import services
from quality_control.restrictions import compte_restreint

register = template.Library()


@register.inclusion_tag("messagerie/_bouton_ecrire.html", takes_context=True)
def bouton_ecrire(context, autre, demande_url="", classe="btn btn-primary btn-sm"):
    """Bouton « Écrire » vers `autre`, ou « Demander une mise en relation » si on ne peut pas encore lui écrire."""
    request = context.get("request")
    user = getattr(request, "user", None)
    etat = {"classe": classe, "mode": ""}
    if user is None or autre is None or not services.peut_utiliser(user) or user.pk == autre.pk:
        return etat
    if services.peut_ecrire(user, autre):
        etat.update(mode="ecrire", url=reverse("messagerie_fil", args=[autre.pk]))
    elif compte_restreint(user):
        etat.update(mode="restreint", raison=services.raison_lecture_seule(user, autre))
    elif demande_url and services.peut_utiliser(autre):
        etat.update(mode="demander", url=demande_url)
    return etat
