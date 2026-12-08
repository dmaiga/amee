from django import forms

from accounts.models import User
from tickets.models import Ticket
from tickets.services import ROLES_UTILISATEURS, membres_bureau


def _style(fields):
    for champ in fields.values():
        if isinstance(champ.widget, forms.Textarea):
            champ.widget.attrs["class"] = "textarea textarea-bordered w-full"
        elif isinstance(champ.widget, forms.Select):
            champ.widget.attrs["class"] = "select select-bordered w-full"
        elif isinstance(champ.widget, forms.CheckboxInput):
            champ.widget.attrs["class"] = "checkbox checkbox-sm"
        else:
            champ.widget.attrs["class"] = "input input-bordered w-full"


class TicketUtilisateurForm(forms.Form):
    sujet = forms.CharField(label="Sujet", max_length=200)
    categorie = forms.ChoiceField(label="Catégorie", choices=Ticket.CATEGORIE_CHOICES)
    texte = forms.CharField(label="Votre message", max_length=5000, widget=forms.Textarea(attrs={"rows": 6}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self.fields)


class TicketBureauForm(TicketUtilisateurForm):
    interne = forms.BooleanField(label="Ticket interne au Bureau", required=False,
                                 help_text="Visible des seuls membres du Bureau.")
    email_utilisateur = forms.EmailField(label="Adresse e-mail de l'utilisateur", required=False)
    assigne_a = forms.ModelChoiceField(label="Assigner à", queryset=User.objects.none(), required=False,
                                       empty_label="Personne pour l'instant")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["assigne_a"].queryset = membres_bureau()
        self.fields["assigne_a"].label_from_instance = lambda u: u.get_full_name() or u.email
        _style(self.fields)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("interne"):
            cleaned["utilisateur"] = None
            return cleaned
        email = (cleaned.get("email_utilisateur") or "").strip()
        if not email:
            self.add_error("email_utilisateur", "Indiquez l'utilisateur concerné, ou cochez « ticket interne ».")
            return cleaned
        utilisateur = User.objects.filter(email__iexact=email, role__in=ROLES_UTILISATEURS).first()
        if utilisateur is None:
            self.add_error("email_utilisateur", "Aucun membre, consultant ou pourvoyeur n'a cette adresse.")
        cleaned["utilisateur"] = utilisateur
        return cleaned


class ReponseForm(forms.Form):
    texte = forms.CharField(label="Votre réponse", max_length=5000, widget=forms.Textarea(attrs={"rows": 4}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        _style(self.fields)
