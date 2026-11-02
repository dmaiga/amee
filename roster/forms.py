from django import forms
from django.forms import ModelForm
from roster.models import ConsultantProfile
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone


class ConsultantApplicationForm(ModelForm):
    """Formulaire d'intégration au roster.

    Tous ses champs relèvent du profil roster: les modifier remet un profil validé en
    validation. La disponibilité se change à part (`ConsultantDisponibiliteForm`).
    """

    publier_profil = forms.BooleanField(
        required=False,
        label="Publier mon nom, mon prénom et ma photo sur le site public de l'AMEE",
    )

    accepte_reglement = forms.BooleanField(
        required=True,
        label="J'ai lu et j'accepte le règlement du roster AMEE.",
        error_messages={"required": "Vous devez accepter le règlement du roster pour continuer."},
    )

    class Meta:
        model = ConsultantProfile

        fields = [
            # ===== ELIGIBILITE =====
            "cv_document",
            "attestations",

            # ===== PROFIL CONSULTANT =====
            "titre_professionnel",
            "resume_public",
            "annees_experience_ees",
            "niveau_seniorite",
            "statut_professionnel",
            "domaines_expertise",
            "secteurs_experience",
            "experience_geographique",
            "langues",
            "certifications",

            "cv_public",
             
            "lien_linkedin",
        ]

        widgets = {
            "cv_document": forms.FileInput(), 
            "cv_public": forms.FileInput(),
            "resume_public": forms.Textarea(attrs={"rows": 4}),
            "secteurs_experience": forms.Textarea(attrs={"rows": 2}),
            "experience_geographique": forms.Textarea(attrs={"rows": 2}),
            "certifications": forms.Textarea(attrs={"rows": 2}),
            "attestations": forms.Textarea(attrs={"rows": 2}),
        }

    # ==================================================
    # DAISYUI AUTO STYLING
    # ==================================================
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cv_document"].required = True
        if self.instance.pk and self.instance.reglement_accepte_le:
            self.fields["accepte_reglement"].initial = True
        if self.instance.pk:
            self.fields["publier_profil"].initial = self.instance.publication_publique
        
        self.fields["langues"].widget.attrs["placeholder"] = \
            "Ex : Français (maternelle), Anglais (intermédiaire)"
        
        self.fields["resume_public"].widget.attrs["placeholder"] = \
                    "Décrivez brièvement votre parcours et vos points forts en quelques lignes..."
        
        self.fields["domaines_expertise"].widget.attrs["placeholder"] = \
            "Ex : Évaluation de projets, Politiques publiques, Environnement"

        self.fields["secteurs_experience"].widget.attrs["placeholder"] = \
            "Ex : Industrie agroalimentaire, Secteur public, Bâtiments tertiaires"  
      
        self.fields["experience_geographique"].widget.attrs["placeholder"] = \
            "Ex : Mali, Sénégal, Côte d'Ivoire"
        
        self.fields["certifications"].widget.attrs["placeholder"] = \
            "Séparer chaque certification par une virgule."

        self.fields["attestations"].widget.attrs["placeholder"] = \
            "Séparer chaque élément par une virgule."
        
 
        for name, field in self.fields.items():
            widget = field.widget

            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = "toggle toggle-success"
                continue

            if isinstance(widget, forms.Select):
                widget.attrs["class"] = "select select-bordered w-full"
                continue

            if isinstance(widget, forms.FileInput):
                widget.attrs["class"] = "file-input file-input-bordered w-full"
                continue

            if isinstance(widget, forms.Textarea):
                widget.attrs["class"] = "textarea textarea-bordered w-full"
                continue

            widget.attrs["class"] = "input input-bordered w-full"

    # ==================================================
    # VALIDATION METIER
    # ==================================================
 
    # ==================================================
    # REVALIDATION
    # ==================================================
    @property
    def modifie_le_profil_valide(self):
        """Vrai si le profil est validé et que la soumission change au moins un champ roster."""
        champs = set(self._meta.fields)
        return self.instance.statut == "VALIDE" and bool(set(self.changed_data) & champs)

    # ==================================================
    # SAVE
    # ==================================================
    def save(self, user, commit=True):
        profil = self.instance
        etait_valide = profil.statut == "VALIDE"
        revalidation = self.modifie_le_profil_valide

        profil = super().save(commit=False)
        profil.user = user

        # Un profil validé que l'on enregistre sans rien changer reste validé.
        if not etait_valide or revalidation:
            profil.statut = "SOUMIS"
        if not profil.reglement_accepte_le or revalidation or not etait_valide:
            profil.reglement_accepte_le = timezone.now()

        self.revalidation_declenchee = etait_valide and revalidation

        # Choix de publication: facultatif, sans effet sur la validation.
        profil.definir_publication(self.cleaned_data.get("publier_profil", False), enregistrer=False)

        if commit:
            profil.full_clean()
            profil.save()

        return profil


class ConsultantDisponibiliteForm(ModelForm):
    """Disponibilité: se change librement, sans revalidation."""

    class Meta:
        model = ConsultantProfile
        fields = ["statut_professionnel", "est_disponible", "publication_publique"]
        labels = {
            "statut_professionnel": "Situation actuelle",
            "est_disponible": "Visible dans le roster et disponible pour de nouvelles missions",
            "publication_publique": "Publier mon nom, mon prénom et ma photo sur le site public de l'AMEE",
        }

    def save(self, commit=True):
        profil = super().save(commit=False)
        profil.definir_publication(self.cleaned_data["publication_publique"], enregistrer=False)
        if commit:
            profil.save()
        return profil

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["statut_professionnel"].widget.attrs["class"] = "select select-bordered w-full"
        self.fields["est_disponible"].widget.attrs["class"] = "toggle toggle-success"
        self.fields["publication_publique"].widget.attrs["class"] = "toggle toggle-success"
