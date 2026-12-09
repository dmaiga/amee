
from django import forms
from accounts.models import User
from missions.models import Mission,MissionApplication
from missions.services import consultants_partageables


class MissionCreateForm(forms.ModelForm):
    consultants_designes = forms.ModelMultipleChoiceField(
        label="Consultants désignés",
        queryset=None,
        required=False,
        widget=forms.CheckboxSelectMultiple,
        help_text="Uniquement les consultants avec qui vous êtes déjà en relation. Vous pourrez en ajouter ou en retirer plus tard.",
    )

    class Meta:
        model = Mission
        fields = [
            "titre",
            "description",
            "objectifs",
            "domaine",
            "niveau_experience_requis",
            "livrables_attendus",
            "localisation",
            "duree_estimee_jours",
            "budget_estime",
            "devise",
            "mode_travail",
            "type_publication",
            "date_fin",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "objectifs": forms.Textarea(attrs={"rows": 4}),
            "livrables_attendus": forms.Textarea(attrs={"rows": 4}),            
            "date_fin": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, pourvoyeur=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["consultants_designes"].queryset = (
            consultants_partageables(pourvoyeur) if pourvoyeur is not None else User.objects.none()
        )
        self.fields["consultants_designes"].label_from_instance = (
            lambda user: user.get_full_name() or user.email
        )

        self.fields["type_publication"].help_text = (
            "Un appel à mission est public par défaut. Choisissez « privé » pour ne le montrer qu'aux consultants que vous désignez."
        )
        for champ, libelle in {
            "titre": "Titre de l'appel à mission",
            "objectifs": "Objectif",
            "description": "Description détaillée",
            "domaine": "Domaine d'expertise",
            "niveau_experience_requis": "Niveau d'expérience requis",
            "mode_travail": "Mode de travail",
            "type_publication": "Visibilité",
        }.items():
            self.fields[champ].label = libelle
        self.fields["date_fin"].label = "Date limite de candidature"
        self.fields["date_fin"].help_text = "Après cette date, l'appel à mission ne sera plus visible aux consultants."
        self.fields["duree_estimee_jours"].label = "Charge estimée (jours/homme)"
        self.fields["budget_estime"].label = "Budget prévisionnel"

    def clean(self):
        cleaned_data = super().clean()
        type_publication = cleaned_data.get("type_publication")
        date_fin = cleaned_data.get("date_fin")

        # Si mission publique → date_fin obligatoire
        if type_publication == "PUBLIQUE" and not date_fin:
            self.add_error(
                "date_fin",
                "Une mission publique doit avoir une date de fin."
            )

        return cleaned_data
    

class MissionApplicationForm(forms.ModelForm):

    class Meta:
        model = MissionApplication
        fields = [
            "message",
            "proposition_technique",
            "proposition_financiere",
        ]

        widgets = {
            "message": forms.Textarea(
                attrs={
                    "rows": 5,
                    "placeholder": (
                        "Expliquez brièvement pourquoi votre profil "
                        "correspond à cette mission (expérience, "
                        "approche méthodologique, disponibilité)."
                    ),
                    "class": "textarea textarea-bordered w-full"
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["message"].help_text = (
            "Note de motivation (30 à 500 mots)."
        )

        for name, field in self.fields.items():
            if isinstance(field.widget, forms.FileInput):
                field.widget.attrs.update({
                    "class": "file-input file-input-bordered w-full"
                })

    # ----------------------------
    # VALIDATION MESSAGE
    # ----------------------------

    def clean_message(self):

        message = self.cleaned_data.get("message", "").strip()

        if message:

            words = message.split()

            if len(words) < 50:
                raise forms.ValidationError(
                    "Votre note de motivation doit contenir "
                    "au moins 50 mots."
                )

            if len(words) > 500:
                raise forms.ValidationError(
                    "Votre message ne doit pas dépasser 500 mots."
                )

        return message

    # ----------------------------
    # VALIDATION GLOBALE
    # ----------------------------

    def clean(self):

        cleaned = super().clean()

        technique = cleaned.get("proposition_technique")
        financiere = cleaned.get("proposition_financiere")

        if not technique and not financiere:
            raise forms.ValidationError(
                "Veuillez joindre au moins un document "
                "(proposition technique ou financière)."
            )

        return cleaned