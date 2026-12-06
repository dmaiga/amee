from django import forms
from django.db import transaction
from django.forms import ModelForm
from roster import referentiel
from roster import reglement
from roster.models import ConsultantProfile
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone


class ConsultantApplicationForm(ModelForm):
    """Formulaire d'intégration au roster.

    Tous ses champs relèvent du profil roster: les modifier remet un profil validé en
    validation. La disponibilité se change à part (`ConsultantDisponibiliteForm`).
    """

    mots_cles = forms.MultipleChoiceField(
        label="Domaines d'expertise principaux",
        choices=referentiel.MOTS_CLES,
        widget=forms.CheckboxSelectMultiple,
        help_text=f"Choisissez jusqu'à {referentiel.MAX_MOTS_CLES} domaines dans la liste.",
        error_messages={"required": "Choisissez au moins un domaine d'expertise."},
    )

    publier_profil = forms.BooleanField(
        required=False,
        label="Montrer mon nom, mon prénom et ma photo aux pourvoyeurs d'emploi connectés",
    )

    accepte_reglement = forms.BooleanField(
        required=True,
        label="J'ai lu et j'accepte le règlement du roster AMEE.",
        error_messages={"required": "Vous devez accepter le règlement du roster pour continuer."},
    )

    def clean_accepte_reglement(self):
        if not settings.DEBUG and not settings.ROSTER_REGLEMENT_APPROUVE:
            raise forms.ValidationError("Le règlement du roster est en cours de validation.")
        return True

    class Meta:
        model = ConsultantProfile

        fields = [
            # ===== ELIGIBILITE =====
            "cv_document",
            "attestations",

            # ===== FORMATION ET ELIGIBILITE =====
            "diplome_principal_niveau",
            "diplome_principal_intitule",
            "diplome_principal_environnement",
            "annee_diplome_principal",
            "autre_diplome_pertinent",
            "annee_autre_diplome",

            # ===== PROFIL CONSULTANT =====
            "titre_professionnel",
            "resume_public",
            "annees_experience_ees",
            "niveau_seniorite",
            "statut_professionnel",
            "domaines_autres",
            "secteurs_experience",
            "experience_geographique",
            "langue_autre_nom",
            "certifications",

            "cv_public",
             
            "lien_linkedin",
            "email_professionnel",
            "telephone_professionnel",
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
        for nom in ("annees_experience_ees", "diplome_principal_niveau", "diplome_principal_intitule", "annee_diplome_principal"):
            self.fields[nom].required = True
        self._preparer_langues()
        self.fields["mots_cles"].initial = self.instance.mots_cles
        self._preremplir_depuis_l_adhesion()
        # Une nouvelle soumission exige un choix explicite ; aucune case précochée.
        self.fields["accepte_reglement"].initial = False
        if self.instance.pk:
            self.fields["publier_profil"].initial = self.instance.publication_publique
        
        self.fields["resume_public"].widget.attrs["placeholder"] = \
                    "Décrivez brièvement votre parcours et vos points forts en quelques lignes..."
        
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
    # ELIGIBILITE
    # ==================================================
    # Les contacts professionnels ne sont pas évalués par le Bureau: les changer ne remet pas en validation.
    SANS_REVALIDATION = {"email_professionnel", "telephone_professionnel"}

    CHAMPS_ELIGIBILITE = (
        "diplome_principal_niveau", "diplome_principal_intitule", "diplome_principal_environnement",
        "annee_diplome_principal", "autre_diplome_pertinent", "annee_autre_diplome", "annees_experience_ees",
    )

    def _preremplir_depuis_l_adhesion(self):
        """Évite de redemander ce que le candidat a déjà déclaré à l'adhésion."""
        if self.instance.diplome_principal_niveau:
            return
        adhesion = getattr(self.instance.user, "membership", None) if self.instance.user_id else None
        if adhesion is None:
            return
        # `initial` contient déjà les champs vides du profil: on les remplace explicitement.
        self.initial["diplome_principal_niveau"] = adhesion.diplome_niveau
        self.initial["diplome_principal_intitule"] = adhesion.diplome_intitule
        self.initial["diplome_principal_environnement"] = adhesion.eligibilite_option == "OPTION1"
        if str(adhesion.annee_diplome or "").isdigit():
            self.initial["annee_diplome_principal"] = int(adhesion.annee_diplome)

    # --- Langues avec niveau CECRL ---
    def _preparer_langues(self):
        niveaux = self.instance.langues_niveaux or {}
        choix = [("", "Je ne parle pas cette langue")] + referentiel.NIVEAUX_CECRL
        for code, libelle in referentiel.LANGUES + [("autre", "Autre langue")]:
            champ = forms.ChoiceField(choices=choix, required=False, label=libelle)
            champ.widget.attrs["class"] = "select select-bordered w-full"
            champ.initial = niveaux.get(code, "")
            self.fields[f"langue_{code}"] = champ

    @property
    def champs_langues(self):
        return [self[f"langue_{code}"] for code, _ in referentiel.LANGUES + [("autre", "")]]

    def clean_mots_cles(self):
        codes = self.cleaned_data["mots_cles"]
        if len(codes) > referentiel.MAX_MOTS_CLES:
            raise ValidationError(f"Choisissez {referentiel.MAX_MOTS_CLES} domaines au maximum.")
        return codes

    def clean_telephone_professionnel(self):
        return referentiel.normaliser_telephone(self.cleaned_data.get("telephone_professionnel", ""))

    def clean(self):
        cleaned = super().clean()
        niveaux = {}
        for code, _ in referentiel.LANGUES + [("autre", "")]:
            niveau = cleaned.get(f"langue_{code}")
            if niveau:
                niveaux[code] = niveau
        if not niveaux:
            self.add_error("langue_fr", "Indiquez au moins une langue de travail avec votre niveau.")
        if niveaux.get("autre") and not cleaned.get("langue_autre_nom"):
            self.add_error("langue_autre_nom", "Indiquez le nom de cette autre langue.")
        self._niveaux_langues = niveaux
        if cleaned.get("autre_diplome_pertinent") and not cleaned.get("annee_autre_diplome"):
            self.add_error("annee_autre_diplome", "Indiquez l'année d'obtention de cet autre diplôme.")
        return cleaned

    def _clean_annee(self, nom):
        annee = self.cleaned_data.get(nom)
        if annee is not None and not 1950 <= annee <= timezone.now().year:
            raise ValidationError(f"Indiquez une année entre 1950 et {timezone.now().year}.")
        return annee

    def clean_annee_diplome_principal(self):
        return self._clean_annee("annee_diplome_principal")

    def clean_annee_autre_diplome(self):
        return self._clean_annee("annee_autre_diplome")

    def clean_annees_experience_ees(self):
        annees = self.cleaned_data.get("annees_experience_ees")
        if annees is not None and annees > 60:
            raise ValidationError("Indiquez un nombre d'années plausible.")
        return annees

    # ==================================================
    # REVALIDATION
    # ==================================================
    @property
    def modifie_le_profil_valide(self):
        """Vrai si le profil est validé et que la soumission change au moins un champ roster."""
        champs = set(self._meta.fields) | {"mots_cles"} | {n for n in self.fields if n.startswith("langue_")}
        champs -= self.SANS_REVALIDATION
        return self.instance.statut == "VALIDE" and bool(set(self.changed_data) & champs)

    # ==================================================
    # SAVE
    # ==================================================
    @transaction.atomic
    def save(self, user, commit=True):
        profil = self.instance
        etait_valide = profil.statut == "VALIDE"
        revalidation = self.modifie_le_profil_valide

        profil = super().save(commit=False)
        profil.user = user

        # Les listes structurées sont la source; les textes lisibles servent à l'affichage et à la recherche.
        profil.mots_cles = self.cleaned_data["mots_cles"]
        profil.langues_niveaux = self._niveaux_langues
        profil.langues = referentiel.texte_langues(profil.langues_niveaux, profil.langue_autre_nom)
        profil.domaines_expertise = ", ".join(
            referentiel.libelles_mots_cles(profil.mots_cles) + ([profil.domaines_autres] if profil.domaines_autres else [])
        )[:500]

        # Un profil validé que l'on enregistre sans rien changer reste validé.
        soumettre = not etait_valide or revalidation
        if profil.reglement_version_acceptee != reglement.VERSION or revalidation or not etait_valide:
            profil.reglement_accepte_le = timezone.now()
            profil.reglement_version_acceptee = reglement.VERSION

        self.revalidation_declenchee = etait_valide and revalidation

        # Enregistrer le dossier vaut vérification: les rappels repartent de zéro.
        profil.profil_verifie_le = timezone.now()
        profil.nb_rappels = 0
        profil.dernier_rappel_le = None

        # Diplômes ou expérience modifiés: le Bureau doit décider à nouveau de l'éligibilité.
        champs_eligibilite_modifies = set(self.changed_data) & set(self.CHAMPS_ELIGIBILITE)

        # Choix de publication: facultatif, sans effet sur la validation.
        profil.definir_publication(self.cleaned_data.get("publier_profil", False), enregistrer=False)

        if commit:
            profil.full_clean()
            profil.save()
            if champs_eligibilite_modifies and profil.eligibilite_decision != "NON_EVALUEE":
                libelles = [self.fields[nom].label for nom in self.CHAMPS_ELIGIBILITE if nom in champs_eligibilite_modifies]
                motif = "Réévaluation demandée après modification par le consultant : " + ", ".join(libelles)
                profil.reinitialiser_eligibilite(motif=motif, par=user)
            if soumettre and profil.statut != "SOUMIS":
                from workflow.transitions import transition_status
                transition_status(profil, "SOUMIS", actor=user, reason="Soumission du profil consultant")
        return profil


class DecisionEligibiliteForm(forms.Form):
    decision = forms.ChoiceField(choices=[
        choix for choix in ConsultantProfile.ELIGIBILITE_DECISION if choix[0] != "NON_EVALUEE"
    ])
    commentaire = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))
    date_decision = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    auteur_decision = forms.CharField(required=False, max_length=255)


class ConsultantDisponibiliteForm(ModelForm):
    """Disponibilité: se change librement, sans revalidation."""

    class Meta:
        model = ConsultantProfile
        fields = ["statut_professionnel", "est_disponible", "publication_publique"]
        labels = {
            "statut_professionnel": "Situation actuelle",
            "est_disponible": "Visible dans le roster et disponible pour de nouvelles missions",
            "publication_publique": "Montrer mon nom, mon prénom et ma photo aux pourvoyeurs d'emploi connectés",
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
