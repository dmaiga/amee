from django.conf import settings
import logging

logger = logging.getLogger(__name__)

# Coordonnées de l'association: une seule source pour tout le site public.
# Les valeurs modifiables viennent de `ParametresAssociation` (backoffice); le reste est fixe.
SITE_INFO = {
    "name": "AMEE",
    "full_name": "Association Malienne des Évaluations Environnementales",
    "tagline": "Association de référence pour l'encadrement des évaluations environnementales au Mali.",
}


def parametres():
    from web_public.models import ParametresAssociation

    try:
        return ParametresAssociation.charger()
    except Exception:  # base indisponible ou table absente: les pages d'erreur doivent toujours s'afficher
        logger.warning("Paramètres de l'association indisponibles, valeurs par défaut utilisées", exc_info=True)
        return ParametresAssociation()


def site_info(request):
    params = parametres()
    site = {
        **SITE_INFO,
        "address_lines": params.lignes_adresse,
        "phone": params.telephone,
        "phone_href": params.telephone_href,
        "email": params.email,
        "linkedin": params.linkedin,
        "reseaux": params.reseaux,
        "recepisse": params.recepisse,
        "apdp_recepisse": params.apdp_recepisse,
    }
    return {"site": site, "params": params, "SITE_DEBUG": settings.DEBUG}
