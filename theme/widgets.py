"""Widgets de la charte des formulaires (docs/conception/candidature-consultant.md)."""
from django import forms


class ListeEtiquettes(forms.SelectMultiple):
    """Choix multiple : une liste déroulante, et la sélection affichée en étiquettes retirables.

    Le champ reste un `<select multiple>` natif : sans JavaScript on retrouve la liste à choix multiple
    classique. `theme/static/theme/js/liste_etiquettes.js` le remplace par la liste déroulante et les étiquettes.

    - `maximum` : nombre maximal de choix, rappelé à l'écran et appliqué côté client ; le serveur contrôle aussi.
    - `autre` : id de l'élément (zone de texte « Autre ») révélé quand la personne choisit « Autre ».
    """

    template_name = "ui/widgets/liste_etiquettes.html"

    def __init__(self, attrs=None, choices=(), maximum=None, autre=None, libelle_autre="Autre"):
        super().__init__(attrs, choices)
        self.maximum = maximum
        self.autre = autre
        self.libelle_autre = libelle_autre

    def get_context(self, name, value, attrs):
        contexte = super().get_context(name, value, attrs)
        contexte["widget"].update({
            "maximum": self.maximum,
            "autre": self.autre,
            "libelle_autre": self.libelle_autre,
        })
        return contexte
