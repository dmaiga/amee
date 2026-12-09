"""Page de revue des composants de l'interface (développement seulement)."""
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import render

from amee.espaces import acces_gestion, gabarit_espace
from theme.forms_demo import FormulaireDemo


@login_required
def composants(request):
    """Montre chaque composant de la charte dans l'espace choisi (`?espace=gestion` pour le backoffice)."""
    if not settings.DEBUG:
        raise Http404
    gestion = request.GET.get("espace") == "gestion" and acces_gestion(request.user)
    erreurs = FormulaireDemo({"nom": "", "courriel": "pas-une-adresse", "secteur": ""})
    erreurs.full_clean()
    return render(request, "theme/composants.html", {
        "base_template": gabarit_espace(request.user, gestion),
        "gestion": gestion,
        "formulaire": FormulaireDemo(),
        "formulaire_erreurs": erreurs,
    })
