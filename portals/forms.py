from django import forms
from missions.models import Mission
from portals.models import ClientProfile
from amee import uploads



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

    def validate_unique(self):
        """Email déjà utilisé: la vue d'inscription gère ce cas sans le révéler au visiteur.

        Sans cette exclusion, le contrôle d'unicité automatique de Django sur
        ClientProfile.email_pro ferait échouer le formulaire avec un message
        "existe déjà", ce qui trahirait l'existence du compte avant même que
        la vue n'ait eu l'occasion d'y répondre de façon neutre.
        """
        exclude = self._get_validation_exclusions()
        exclude.add("email_pro")
        try:
            self.instance.validate_unique(exclude=exclude)
        except forms.ValidationError as error:
            self._update_errors(error)


from django import forms
from memberships.models import Membership
from django import forms
class CandidatRegistrationForm(DesignSystemFormMixin, forms.Form):
    """Étape 1 de l'adhésion: prise de contact seulement, aucun document."""

    first_name = forms.CharField(label="Prénom", max_length=150)
    last_name = forms.CharField(label="Nom", max_length=150)
    email = forms.EmailField(label="Adresse email")
    phone = forms.CharField(
        label="Téléphone", max_length=30,
        help_text="Avec l'indicatif du pays, par exemple +223 70 00 00 00.",
    )
    pays_residence = forms.CharField(label="Pays de résidence (facultatif)", max_length=255, required=False)
    accepte_donnees = forms.BooleanField(
        label="J'accepte que l'AMEE traite mes données personnelles pour examiner ma demande d'adhésion.",
        error_messages={"required": "Vous devez accepter le traitement de vos données pour continuer."},
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_design_system()
        self.fields["accepte_donnees"].widget.attrs.pop("class", None)
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["first_name"].widget.attrs["autocomplete"] = "given-name"
        self.fields["last_name"].widget.attrs["autocomplete"] = "family-name"
        self.fields["phone"].widget.attrs.update({"autocomplete": "tel", "inputmode": "tel"})
        self.fields["pays_residence"].widget.attrs["autocomplete"] = "country-name"

    def clean_email(self):
        return self.cleaned_data["email"].strip().lower()


class AdhesionDossierForm(DesignSystemFormMixin, forms.ModelForm):
    """Étape 2, dans l'espace du candidat: éligibilité et pièces justificatives."""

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
            "cv_document": forms.FileInput(),
            "diplome_document": forms.FileInput(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_design_system()
        for nom in ("eligibilite_option", "diplome_niveau", "diplome_intitule", "annee_diplome",
                    "cv_document", "diplome_document"):
            self.fields[nom].required = True
        self.fields["annee_diplome"].widget.attrs.update({"inputmode": "numeric", "maxlength": "4"})
        for name in ("cv_document", "diplome_document"):
            attrs = self.fields[name].widget.attrs
            attrs["data-accept"] = ",".join(uploads.accepted_extensions(uploads.DOCUMENT))
            attrs["data-max-mb"] = str(uploads.max_mb())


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
