from django.conf import settings

# Coordonnees de l'association: une seule source pour tout le site public.
SITE_INFO = {
    "name": "AMEE",
    "full_name": "Association Malienne des Évaluations Environnementales",
    "tagline": "Association de référence pour l'encadrement des évaluations environnementales au Mali.",
    "address_lines": ["Yirimadio, Bamako, Mali", "Immeuble AMEE"],
    "phone": "76 56 03 06",
    "phone_href": "+22376560306",
    "email": "contact@amee-ml.com",
    "linkedin": "https://www.linkedin.com/company/association-malienne-de-l-evaluation-environnementale/",
    "recepisse": "Récépissé N° 0134/G-DB",
}


def site_info(request):
    return {"site": SITE_INFO, "SITE_DEBUG": settings.DEBUG}
