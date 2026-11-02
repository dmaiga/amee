from django import forms
from missions.models import Mission
from portals.models import ClientProfile
from django.core.exceptions import ValidationError
import os


ALLOWED_EXTENSIONS = ["pdf", "doc", "docx"]
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 Mo

def validate_file_extension(file):
    ext = os.path.splitext(file.name)[1].lower().replace(".", "")
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            "Format non autorisé. Seuls PDF ou Word (.doc, .docx) sont acceptés."
        )

def validate_file_size(file):
    if file.size > MAX_FILE_SIZE:
        raise ValidationError("Fichier trop volumineux (10 Mo maximum).")

class MissionCreateForm(forms.ModelForm):
    class Meta:
        model = Mission
        fields = [
            "titre", "description", "domaine", 
            "localisation", "duree_estimee_jours", "budget_estime",
        ]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # On applique dynamiquement les classes DaisyUI à tous les champs
        for field_name, field in self.fields.items():
            if isinstance(field.widget, forms.Textarea):
                field.widget.attrs.update({"class": "textarea textarea-bordered w-full bg-base-100"})
            else:
                field.widget.attrs.update({"class": "input input-bordered w-full bg-base-100"})

class ClientProfileForm(forms.ModelForm):

    class Meta:
        model = ClientProfile
        fields = [
            "nom_entreprise",
            "secteur_activite",
            "email_pro",
            "telephone_pro",
            "nom_contact",
            "fonction_contact",
            "logo",
        ]

        widgets = {
            "nom_entreprise": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "secteur_activite": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "email_pro": forms.EmailInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "telephone_pro": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "nom_contact": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "fonction_contact": forms.TextInput(
                attrs={"class": "input input-bordered w-full"}
            ),
            "logo": forms.FileInput(attrs={
                "class": "file-input file-input-bordered w-full",
                "accept": "image/*",
                "id": "logoInput"
            }),
        }             


from django import forms
from portals.models import ClientProfile

from django import forms
from portals.models import ClientProfile


class DesignSystemFormMixin:
    """Applique les classes du design system du site public aux widgets."""

    def _apply_design_system(self):
        for field in self.fields.values():
            attrs = field.widget.attrs
            attrs["class"] = "input"
            if field.required:
                attrs["required"] = True


class ClientRegistrationForm(DesignSystemFormMixin, forms.ModelForm):

    class Meta:
        model = ClientProfile
        fields = [
            "nom_entreprise",
            "secteur_activite",
            "email_pro",
            "telephone_pro",
            "nom_contact",
            "fonction_contact",
            
        ]

        widgets = {
            "nom_entreprise": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Nom officiel de l’entreprise"
            }),
            "secteur_activite": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Ex: Environnement, Audit, BTP..."
            }),
            "email_pro": forms.EmailInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "contact@entreprise.com"
            }),
            "telephone_pro": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "+223..."
            }),
            "nom_contact": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Nom du responsable"
            }),
            "fonction_contact": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Directeur, RH..."
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_design_system()
        self.fields["email_pro"].widget.attrs["autocomplete"] = "email"
        self.fields["telephone_pro"].widget.attrs["autocomplete"] = "tel"


from django import forms
from memberships.models import Membership
from django import forms
from memberships.models import Membership


class MembershipRegistrationForm(DesignSystemFormMixin, forms.ModelForm):

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            "class": "input input-bordered w-full",
            "placeholder": "Votre email"
        })
    )

    first_name = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": "input input-bordered w-full",
            "placeholder": "Prénom"
        })
    )

    last_name = forms.CharField(
        widget=forms.TextInput(attrs={
            "class": "input input-bordered w-full",
            "placeholder": "Nom"
        })
    )

    phone = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "input input-bordered w-full",
            "placeholder": "+223..."
        })
    )

    class Meta:
        model = Membership
        fields = [
            "eligibilite_option",
            "diplome_niveau",
            "diplome_intitule",
            "annee_diplome",
            "cv_document",
            "diplome_document",
        ]

        widgets = {
            "eligibilite_option": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),
            "diplome_niveau": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),
            "diplome_intitule": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Intitulé du diplôme"
            }),
            "annee_diplome": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Année d’obtention"
            }),
            "cv_document": forms.FileInput(attrs={
                "class": "file-input file-input-bordered w-full",
                "accept": ".pdf,.doc,.docx",
                "required": True,
                
            }),
            "diplome_document": forms.FileInput(attrs={
                "class": "file-input file-input-bordered w-full",
                "accept": ".pdf,.doc,.docx",
                "required": True,
            }),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_design_system()
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["first_name"].widget.attrs["autocomplete"] = "given-name"
        self.fields["last_name"].widget.attrs["autocomplete"] = "family-name"
        self.fields["phone"].widget.attrs["autocomplete"] = "tel"
        self.fields["annee_diplome"].widget.attrs.update({"inputmode": "numeric", "maxlength": "4"})
        # champs d'éligibilité renseignés à l'étape 2, documents à l'étape 3
        for name in ("cv_document", "diplome_document"):
            attrs = self.fields[name].widget.attrs
            attrs["class"] = "input"
            attrs["data-accept"] = ",".join(ALLOWED_EXTENSIONS)
            attrs["data-max-mb"] = str(MAX_FILE_SIZE // (1024 * 1024))

    def clean_cv_document(self):
        file = self.cleaned_data.get("cv_document")
        if file:
            validate_file_extension(file)
            validate_file_size(file)
        return file


    def clean_diplome_document(self):
        file = self.cleaned_data.get("diplome_document")
        if file:
            validate_file_extension(file)
            validate_file_size(file)
        return file

from django.contrib.auth.forms import SetPasswordForm
from django import forms


class CustomSetPasswordForm(SetPasswordForm):

    new_password1 = forms.CharField(
        label="Nouveau mot de passe",
        widget=forms.PasswordInput(attrs={
            "class": "input",
            "autocomplete": "new-password",
        }),
        help_text="Minimum 8 caractères."
    )

    new_password2 = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(attrs={
            "class": "input",
            "autocomplete": "new-password",
        }),
        help_text="Entrez le même mot de passe pour confirmation."
    )