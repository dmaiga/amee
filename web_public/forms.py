from django import forms


OBJETS_CONTACT = [
    "Adhésion et cotisation",
    "Roster des consultants",
    "Partenariat ou collaboration",
    "Événements, formations et publications",
    "Autre",
]


class ContactForm(forms.Form):
    """Formulaire de contact du site public."""

    prenom = forms.CharField(label="Prénom", max_length=80)
    nom = forms.CharField(label="Nom", max_length=80)
    email = forms.EmailField(label="Adresse email", max_length=254)
    telephone = forms.CharField(
        label="Téléphone", max_length=25, required=False,
        help_text="Pour qu'on puisse vous rappeler si besoin.",
    )
    subject = forms.ChoiceField(
        label="Objet", choices=[("", "Choisissez l'objet de votre message")] + [(o, o) for o in OBJETS_CONTACT],
        error_messages={"required": "Choisissez l'objet de votre message."},
    )
    message = forms.CharField(
        label="Message", min_length=15, max_length=5000,
        widget=forms.Textarea(attrs={"rows": 6}),
        error_messages={"min_length": "Votre message est trop court (15 caractères minimum)."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs["class"] = "input"
        self.fields["prenom"].widget.attrs["autocomplete"] = "given-name"
        self.fields["nom"].widget.attrs["autocomplete"] = "family-name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["telephone"].widget.attrs.update({"autocomplete": "tel", "inputmode": "tel"})

    def clean_prenom(self):
        return " ".join(self.cleaned_data["prenom"].split())

    def clean_nom(self):
        return " ".join(self.cleaned_data["nom"].split())

    def clean_telephone(self):
        numero = " ".join(self.cleaned_data["telephone"].split())
        if numero:
            chiffres = [c for c in numero if c.isdigit()]
            if not 6 <= len(chiffres) <= 15 or any(not (c.isdigit() or c in "+ ().-") for c in numero):
                raise forms.ValidationError("Numéro de téléphone invalide (ex. +223 76 00 00 00).")
        return numero

    @property
    def nom_complet(self):
        return f"{self.cleaned_data['prenom']} {self.cleaned_data['nom']}"


class NewsletterForm(forms.Form):
    email = forms.EmailField(max_length=254)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()
