"""Formulaire d'exemple de la page de revue des composants (hors production)."""
from django import forms


class FormulaireDemo(forms.Form):
    nom = forms.CharField(label="Nom complet", help_text="Tel qu'il apparaîtra dans l'annuaire.")
    courriel = forms.EmailField(label="Adresse e-mail")
    secteur = forms.ChoiceField(label="Secteur", choices=[("", "Choisir…"), ("mines", "Mines"), ("eau", "Eau")])
    presentation = forms.CharField(label="Présentation", widget=forms.Textarea(attrs={"rows": 4}), required=False)
    piece = forms.FileField(label="Pièce jointe", required=False, help_text="PDF, 5 Mo maximum.")
    visible = forms.BooleanField(label="Rendre mon profil visible", required=False,
                                 help_text="Vous pouvez revenir en profil privé à tout moment.")
