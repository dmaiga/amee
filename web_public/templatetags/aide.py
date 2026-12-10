from django import template

from web_public.context_processors import parametres
from web_public.models import QuestionFrequente

register = template.Library()


@register.inclusion_tag("web_public/components/aide_rapide.html")
def aide_rapide():
    """Boutons flottants du site public : WhatsApp (si un numéro est renseigné) et aide rapide (questions fréquentes)."""
    params = parametres()
    try:
        questions = [
            {"question": q.question, "reponse": q.reponse_affichee(params)}
            for q in QuestionFrequente.objects.filter(actif=True)[:8]
        ]
    except Exception:  # une page d'erreur doit toujours s'afficher, même base indisponible
        questions = []
    return {"whatsapp": params.whatsapp_chiffres, "questions": questions}
