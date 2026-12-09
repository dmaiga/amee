from django import forms
from missions.models import Mission
from portals.models import PourvoyeurProfile, SecteurActivitePourvoyeur
from amee import uploads


class SecteurActiviteFormMixin:
    """Secteur d'activité du pourvoyeur : référentiel + option « Autre », sans texte libre direct."""

    AUTRE = "autre"

    def _preparer_secteur_activite(self):
        self.secteur_terms = list(SecteurActivitePourvoyeur.objects.filter(est_actif=True))
        if self.instance.pk and self.instance.secteur_activite_catalogue_id:
            if not any(t.pk == self.instance.secteur_activite_catalogue_id for t in self.secteur_terms):
                self.secteur_terms.append(self.instance.secteur_activite_catalogue)

        choices = (
            [("", "Sélectionnez un secteur")]
            + [(str(term.pk), term.libelle) for term in self.secteur_terms]
            + [(self.AUTRE, "Autre (précisez)")]
        )
        if self.instance.pk and self.instance.secteur_activite_catalogue_id:
            initial = str(self.instance.secteur_activite_catalogue_id)
        elif self.instance.pk and self.instance.secteur_activite_autre:
            initial = self.AUTRE
        else:
            initial = ""

        self.fields["secteur_activite_choix"] = forms.ChoiceField(
            label="Secteur d'activité", choices=choices, initial=initial,
        )
        self.fields["secteur_activite_autre"].required = False
        self.fields["secteur_activite_autre"].label = "Précisez votre secteur"

    def clean(self):
        cleaned = super().clean()
        choix = cleaned.pop("secteur_activite_choix", None)
        if choix == self.AUTRE:
            if not cleaned.get("secteur_activite_autre"):
                self.add_error("secteur_activite_autre", "Précisez votre secteur d'activité.")
            cleaned["secteur_activite_catalogue"] = None
        elif choix:
            terme = next((t for t in self.secteur_terms if str(t.pk) == choix), None)
            if terme is None:
                self.add_error("secteur_activite_choix", "Ce secteur n'est plus disponible.")
            else:
                cleaned["secteur_activite_catalogue"] = terme
                cleaned["secteur_activite_autre"] = ""
        else:
            self.add_error("secteur_activite_choix", "Choisissez un secteur d'activité.")
        return cleaned

    def save(self, commit=True):
        profil = super().save(commit=False)
        profil.secteur_activite_catalogue = self.cleaned_data.get("secteur_activite_catalogue")
        profil.secteur_activite_autre = self.cleaned_data.get("secteur_activite_autre", "")
        if commit:
            profil.save()
        return profil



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

class PourvoyeurProfileForm(SecteurActiviteFormMixin, forms.ModelForm):

    class Meta:
        model = PourvoyeurProfile
        fields = [
            "nom_entreprise",
            "secteur_activite_autre",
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
            "secteur_activite_autre": forms.TextInput(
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._preparer_secteur_activite()
        self.fields["secteur_activite_choix"].widget.attrs["class"] = "select select-bordered w-full"


from django import forms
from portals.models import PourvoyeurProfile

from django import forms
from portals.models import PourvoyeurProfile


class DesignSystemFormMixin:
    """Applique les classes du design system du site public aux widgets."""

    def _apply_design_system(self):
        for field in self.fields.values():
            attrs = field.widget.attrs
            attrs["class"] = "input"
            if field.required:
                attrs["required"] = True


class PourvoyeurRegistrationForm(SecteurActiviteFormMixin, DesignSystemFormMixin, forms.ModelForm):

    class Meta:
        model = PourvoyeurProfile
        fields = [
            "nom_entreprise",
            "secteur_activite_autre",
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
            "secteur_activite_autre": forms.TextInput(attrs={
                "class": "input input-bordered w-full",
                "placeholder": "Précisez votre secteur"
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
        self._preparer_secteur_activite()
        self._apply_design_system()
        self.fields["email_pro"].widget.attrs["autocomplete"] = "email"
        self.fields["telephone_pro"].widget.attrs["autocomplete"] = "tel"

    def validate_unique(self):
        """Email déjà utilisé: la vue d'inscription gère ce cas sans le révéler au visiteur.

        Sans cette exclusion, le contrôle d'unicité automatique de Django sur
        PourvoyeurProfile.email_pro ferait échouer le formulaire avec un message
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


class AdhesionDossierForm(forms.ModelForm):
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
        for nom in ("eligibilite_option", "diplome_niveau", "diplome_intitule", "annee_diplome",
                    "cv_document", "diplome_document"):
            self.fields[nom].required = True
        self.fields["eligibilite_option"].label = "Critère d'éligibilité"
        self.fields["diplome_niveau"].label = "Niveau du dernier diplôme"
        self.fields["diplome_intitule"].label = "Intitulé du diplôme"
        self.fields["annee_diplome"].label = "Année d'obtention"
        self.fields["cv_document"].label = "Votre CV"
        self.fields["diplome_document"].label = "Justificatif du diplôme"
        self.fields["cv_document"].help_text = "PDF ou Word, 10 Mo maximum."
        self.fields["diplome_document"].help_text = "Copie de votre diplôme. PDF ou Word, 10 Mo maximum."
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
