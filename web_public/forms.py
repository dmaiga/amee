from django import forms


class ContactForm(forms.Form):
    """Formulaire de contact du site public."""

    name = forms.CharField(label="Nom complet", max_length=120)
    email = forms.EmailField(label="Adresse email", max_length=254)
    subject = forms.CharField(label="Objet", max_length=150)
    message = forms.CharField(
        label="Message", min_length=10, max_length=5000,
        widget=forms.Textarea(attrs={"rows": 6}),
        error_messages={"min_length": "Votre message est trop court (10 caractères minimum)."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs["class"] = "input"
        self.fields["name"].widget.attrs["autocomplete"] = "name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"

    def clean_subject(self):
        # Pas de saut de ligne dans un objet d'email (injection d'en-têtes).
        return " ".join(self.cleaned_data["subject"].split())

    def clean_name(self):
        return " ".join(self.cleaned_data["name"].split())


class NewsletterForm(forms.Form):
    email = forms.EmailField(max_length=254)

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()
