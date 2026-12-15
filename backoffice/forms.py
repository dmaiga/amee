from amee.uploads import DOCUMENT, UploadValidator
from django import forms
from cms.models import Article,ArticleDocument,Resource,ResourceDocument,Opportunity
from organizations.models import Organization
from tresorerie.forms import PaymentMetadataMixin
from django.utils import timezone
from accounts.models import User
from quality_control.models import IncidentReview

FORMAT_DATE_HEURE = "%Y-%m-%dT%H:%M"
# Types d'article qui ne se créent plus ici : ils ont leur propre famille (Opportunités) ou n'ont plus lieu d'être.
TYPES_ARTICLE_RETIRES = ("OPPORTUNITE", "APPEL", "PARTENARIAT")


def champ_date_heure(label="Date de publication", aide=""):
    """Champ date et heure (navigateur) qui réaffiche la valeur enregistrée."""
    return forms.DateTimeField(
        required=False, label=label, help_text=aide, input_formats=[FORMAT_DATE_HEURE, "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"],
        widget=forms.DateTimeInput(attrs={"type": "datetime-local", "class": "input input-bordered w-full"}, format=FORMAT_DATE_HEURE),
    )


class ArticleForm(forms.ModelForm):
    date_publication = champ_date_heure(aide="Vide : publié tout de suite. Date à venir : publication programmée.")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Les types « Opportunité », « Appel » et « Partenariat » ne se choisissent plus à la création ;
        # un article existant de l'un de ces types le garde.
        actuel = self.instance.type if self.instance and self.instance.pk else None
        self.fields["type"].choices = [
            (cle, libelle) for cle, libelle in Article.TYPE_CHOICES
            if cle not in TYPES_ARTICLE_RETIRES or cle == actuel
        ]

    class Meta:
        model = Article
        fields = [
            "titre_fr", "titre_en",
            "type",
            "contenu_fr", "contenu_en",
            "image",
            "publie",
            "a_la_une",
            "date_publication",
            "lien_externe",
        ]

        widgets = {

            "titre_fr": forms.TextInput(attrs={"class": "input input-bordered w-full", "placeholder": "Titre en français"}),
            "titre_en": forms.TextInput(attrs={"class": "input input-bordered w-full", "placeholder": "Title in English"}),
            
            # Contenus
            "contenu_fr": forms.Textarea(attrs={"rows": 8, "class": "textarea textarea-bordered w-full"}),
            "contenu_en": forms.Textarea(attrs={"rows": 8, "class": "textarea textarea-bordered w-full"}),
           
            "type": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": "file-input file-input-bordered w-full"
            }),

            "lien_externe": forms.Textarea(attrs={
                "class": "input input-bordered w-full"
            }),

            "publie": forms.CheckboxInput(attrs={
                "class": "toggle toggle-success"
            }),

            "a_la_une": forms.CheckboxInput(attrs={
                "class": "toggle toggle-primary"
            }),
        }

class ArticleDocumentForm(forms.ModelForm):
    class Meta:
        model = ArticleDocument
        fields = ["titre", "fichier"]
        widgets = {
            "titre": forms.TextInput(attrs={"class": "input input-bordered w-full", "placeholder": "Titre du document (facultatif)"}),
            "fichier": forms.ClearableFileInput(attrs={"class": "file-input file-input-bordered w-full"}),
        }


ArticleDocumentFormSet = forms.inlineformset_factory(
    Article, ArticleDocument, form=ArticleDocumentForm, extra=0, can_delete=True,
)


class ResourceDocumentForm(forms.ModelForm):
    class Meta:
        model = ResourceDocument
        fields = ["titre", "fichier"]
        widgets = {
            "titre": forms.TextInput(attrs={"class": "input input-bordered w-full", "placeholder": "Nom du document"}),
            "fichier": forms.ClearableFileInput(attrs={"class": "file-input file-input-bordered w-full"}),
        }

    def clean_fichier(self):
        fichier = self.cleaned_data.get("fichier")
        if fichier and fichier.size > 10 * 1024 * 1024:
            raise forms.ValidationError("Le fichier ne doit pas dépasser 10 Mo.")
        return fichier


ResourceDocumentFormSet = forms.inlineformset_factory(
    Resource, ResourceDocument, form=ResourceDocumentForm, extra=0, can_delete=True,
)


class ResourceForm(forms.ModelForm):

    class Meta:
        model = Resource
        fields = [
            "titre_fr", "titre_en",
            "description_fr", "description_en",
            "fichier",
            "categorie",
            "reserve_aux_membres",
            "publie",
            "date_publication",
        ]

        labels = {
            "titre": "Titre",
            "description": "Description",
            "fichier": "Fichier à télécharger",
            "categorie": "Catégorie",
            "reserve_aux_membres": "Réservé aux membres",
        }

        widgets = {
            "titre_fr": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
            "titre_en": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
           

            "description_fr": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 8
            }),
            "description_en": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 8
            }),
            "categorie": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),

            "fichier": forms.ClearableFileInput(attrs={
                "class": "file-input file-input-bordered w-full"
            }),
            "reserve_aux_membres": forms.CheckboxInput(attrs={
                "class": "toggle toggle-success",
                
            }),
            "publie": forms.CheckboxInput(attrs={"class": "toggle toggle-success"}),
        }

    date_publication = champ_date_heure(aide="Vide : publiée tout de suite. Date à venir : publication programmée.")
    # ✅ EN DEHORS DE META
    def clean_fichier(self):
        fichier = self.cleaned_data.get("fichier")

        if fichier and fichier.size > 10 * 1024 * 1024:
            raise forms.ValidationError(
                "Le fichier ne doit pas dépasser 10MB."
            )

        return fichier

class OpportunityForm(forms.ModelForm):
    date_publication = champ_date_heure(aide="Vide : publiée tout de suite. Date à venir : publication programmée.")

    class Meta:
        model = Opportunity
        fields = [
            "titre_fr", "titre_en",
            "description_fr", "description_en",
            "type",
            "date_limite",
            "lien_externe",
            "reserve_aux_membres",
            "fichier_joint",
            "publie",
            "date_publication",
        ]

        widgets = {
            "titre_fr": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
            "titre_en": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
           

            "description_fr": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 8
            }),
            "description_en": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 8
            }),

            "type": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),

            "date_limite": forms.DateInput(attrs={
                "type": "date",
                "class": "input input-bordered w-full"
            }),

            "fichier_joint": forms.ClearableFileInput(attrs={
                "class": "file-input file-input-bordered w-full"
            }),

            "lien_externe": forms.Textarea(attrs={
                "class": "input input-bordered w-full"
            }),
            "reserve_aux_membres": forms.CheckboxInput(attrs={
                "class": "toggle toggle-success",
                
            }),

            "publie": forms.CheckboxInput(attrs={
                "class": "toggle toggle-success"
            }),
        }

class AffecterIncidentForm(forms.ModelForm):

    class Meta:
        model = IncidentReview
        fields = ["enqueteur"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        from tickets.services import membres_bureau

        # Un enquêteur doit avoir accès à la gestion.
        enqueteurs = membres_bureau()

        self.fields["enqueteur"].queryset = enqueteurs

        self.fields["enqueteur"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })

        # UX affichage humain
        self.fields["enqueteur"].label_from_instance = (
            lambda u: (
                f"{u.first_name} {u.last_name}".strip()
                if u.first_name or u.last_name
                else u.email
            )
        )

        self.fields["enqueteur"].empty_label = "— Sélectionner un enquêteur —"
      
class StatuerIncidentForm(forms.ModelForm):
    """Clôture d'un incident par l'enquêteur.

    Le niveau de la sanction n'est pas saisi: il suit le nombre de sanctions des 12 derniers mois
    du consultant (voir `quality_control.sanctions.niveau_suivant`).
    """

    DECISIONS = [
        ("NON_LIEU", "Non lieu (aucune sanction)"),
        ("SANCTION", "Incident confirmé: appliquer la sanction"),
    ]

    decision = forms.ChoiceField(choices=DECISIONS, label="Décision")
    duree_mois = forms.TypedChoiceField(
        required=False, coerce=int, empty_value=None,
        choices=[("", "—"), (1, "1 mois"), (2, "2 mois"), (3, "3 mois")],
        label="Durée de la suspension",
        help_text="Obligatoire quand la sanction est une suspension (deuxième sanction sur 12 mois).",
    )

    class Meta:
        model = IncidentReview
        fields = ["rapport_enquete", "decision"]

        widgets = {
            "rapport_enquete": forms.Textarea(attrs={
                "rows": 6,
                "class": "textarea textarea-bordered w-full"
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from quality_control.sanctions import niveau_suivant

        self.niveau_prevu = niveau_suivant(self.instance.cible) if self.instance.pk else 1
        self.fields["decision"].widget.attrs.update({"class": "select select-bordered w-full"})
        self.fields["duree_mois"].widget.attrs.update({"class": "select select-bordered w-full"})

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("decision") == "SANCTION" and self.niveau_prevu == 2 and not cleaned.get("duree_mois"):
            self.add_error("duree_mois", "Indiquez la durée de la suspension (1 à 3 mois).")
        if cleaned.get("decision") == "SANCTION" and not (cleaned.get("rapport_enquete") or "").strip():
            self.add_error("rapport_enquete", "Le rapport d'enquête est obligatoire pour confirmer un incident.")
        return cleaned


class EnrolementPaiementForm(forms.Form):

    OPERATION_CHOICES = [
        ("FULL", "Adhésion + Cotisation"),
        ("ADHESION", "Adhésion seule"),
        ("COTISATION", "Cotisation seule"),
    ]
    ELIGIBILITE = [
        ("OPTION1", "Env/Social + 2 ans"),
        ("OPTION2", "Autre domaine + 5 ans"),
    ]
    DIPLOME_NIVEAU = [
        ("LICENCE", "Licence"),
        ("MASTER", "Master"),
        ("DOCTORAT", "Doctorat"),
        ("AUTRE", "Autre"),
    ]
    

    eligibilite_option = forms.ChoiceField(choices=ELIGIBILITE)
    cv_document = forms.FileField(required=False, validators=[UploadValidator(DOCUMENT)])

    diplome_niveau = forms.ChoiceField(
        choices=DIPLOME_NIVEAU,
        label="Niveau du diplôme"
    )

    diplome_intitule = forms.CharField(
        label="Intitulé du diplôme"
    )
    annee_diplome = forms.CharField(
        label="Année d'obtention"
    )


    diplome_document = forms.FileField(
        required=False,
        validators=[UploadValidator(DOCUMENT)],
        label="Diplôme (scan ou PDF)"
    )

    # --- identité ---
    email = forms.EmailField(label="Email")
    first_name = forms.CharField(label="Prénom")
    last_name = forms.CharField(label="Nom")
    phone = forms.CharField(required=False, label="Téléphone")

    # --- organisation ---
    organization = forms.ModelChoiceField(
        queryset=Organization.objects.filter(est_actif=True),
        required=False,
        empty_label="Aucune organisation affiliée"
    )

    # --- paiement ---
    operation = forms.ChoiceField(choices=OPERATION_CHOICES)
    montant = forms.IntegerField(min_value=1000)
    description = forms.CharField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # inputs texte / email / number
        for name in ["email", "first_name", "last_name", "phone", "montant"]:
            self.fields[name].widget.attrs.update({
                "class": "input input-bordered w-full",
            })
        self.fields["eligibilite_option"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })
        self.fields["cv_document"].widget.attrs.update({
            "class": "file-input file-input-bordered w-full"
        })
        self.fields["diplome_niveau"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })
        
        self.fields["diplome_intitule"].widget.attrs.update({
            "class": "input input-bordered w-full"
        })
        
        self.fields["annee_diplome"].widget.attrs.update({
            "class": "input input-bordered w-full"
        })
        
        self.fields["diplome_document"].widget.attrs.update({
            "class": "file-input file-input-bordered w-full"
        })
        # textarea
        self.fields["description"].widget.attrs.update({
            "class": "textarea textarea-bordered w-full",
            "rows": 3
        })

        # selects
        self.fields["operation"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })

        self.fields["organization"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })


from django import forms

INPUT = "input input-bordered w-full"
SELECT = "select select-bordered w-full"
TEXTAREA = "textarea textarea-bordered w-full"


class PaiementCreationOrganisationForm(forms.Form):

    OPERATION_CHOICES = [
        ("FULL", "Adhésion + Cotisation"),
        ("ADHESION", "Adhésion seule"),
    ]

    operation = forms.ChoiceField(
        choices=OPERATION_CHOICES,
        label="Type d’opération",
        widget=forms.Select(attrs={"class": SELECT})
    )

    montant_adhesion = forms.IntegerField(
        min_value=1000,
        label="Montant adhésion",
        widget=forms.NumberInput(attrs={"class": INPUT})
    )

    montant_cotisation = forms.IntegerField(
        required=False,
        min_value=1000,
        label="Montant cotisation (si FULL)",
        widget=forms.NumberInput(attrs={"class": INPUT})
    )

    description = forms.CharField(
        required=False,
        label="Description",
        widget=forms.Textarea(attrs={
            "class": TEXTAREA,
            "rows": 3
        })
    )

    def clean(self):
        cleaned = super().clean()

        operation = cleaned.get("operation")
        cotisation = cleaned.get("montant_cotisation")

        if operation == "FULL" and not cotisation:
            raise forms.ValidationError(
                "Montant cotisation requis pour une opération FULL."
            )

        return cleaned
    

class DateAffiliationOrganisationForm(forms.ModelForm):
    class Meta:
        model = Organization
        fields = ["date_affiliation"]
        labels = {"date_affiliation": "Date réelle d'affiliation"}
        widgets = {"date_affiliation": forms.DateInput(attrs={"type": "date", "class": "input input-bordered"})}

    def clean_date_affiliation(self):
        valeur = self.cleaned_data["date_affiliation"]
        if valeur and valeur > timezone.localdate():
            raise forms.ValidationError("La date d'affiliation ne peut pas être dans le futur.")
        return valeur


class OrganizationForm(forms.ModelForm):

    class Meta:
        model = Organization
        fields = [
            "nom", "sigle", "email_contact", "telephone", "siege", "site_web",
            "representant_nom", "representant_fonction", "representant_email", "logo",
        ]
        labels = {
            "nom": "Nom officiel", "sigle": "Sigle", "email_contact": "Adresse e-mail de contact",
            "telephone": "Téléphone", "siege": "Siège", "site_web": "Site web",
            "representant_nom": "Nom du représentant", "representant_fonction": "Fonction du représentant",
            "representant_email": "Adresse e-mail du représentant", "logo": "Logo",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["nom"].widget.attrs["placeholder"] = "Nom officiel du bureau"
        self.fields["email_contact"].widget.attrs["placeholder"] = "contact@organisation.org"
        self.fields["telephone"].widget.attrs["placeholder"] = "+223 XX XX XX XX"
        self.fields["siege"].widget.attrs["placeholder"] = "Ville / adresse du siège"
        self.fields["site_web"].widget.attrs["placeholder"] = "https://…"
        self.fields["representant_fonction"].widget.attrs["placeholder"] = "Président, secrétaire général…"
        if self.instance.pk:
            self.fields["date_affiliation"] = forms.DateField(
                required=False, label="Date réelle d'affiliation",
                initial=self.instance.date_affiliation,
                widget=forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                help_text="Saisir uniquement une date confirmée. Effacer le champ pour retirer une date incertaine.",
            )

    def clean_date_affiliation(self):
        valeur = self.cleaned_data.get("date_affiliation")
        if valeur and valeur > timezone.localdate():
            raise forms.ValidationError("La date d'affiliation ne peut pas être dans le futur.")
        return valeur

    def save(self, commit=True):
        organisation = super().save(commit=False)
        if "date_affiliation" in self.fields and "date_affiliation" in self.changed_data:
            organisation.date_affiliation = self.cleaned_data.get("date_affiliation")
            organisation.date_affiliation_verifiee = bool(organisation.date_affiliation)
        if commit:
            organisation.save()
        return organisation


# Deprecier a utilise now cotisationOrganisationForm
class EnrolementOrganisationForm(forms.Form):

    OPERATION_CHOICES = [
        ("FULL", "Adhésion + Cotisation"),
        ("ADHESION", "Adhésion seule"),
        ("COTISATION", "Cotisation seule"),
    ]

    organization = forms.ModelChoiceField(
        queryset=Organization.objects.filter(est_actif=True),
        label="Organisation",
        empty_label="Choisir une organisation"
    )

    operation = forms.ChoiceField(choices=OPERATION_CHOICES)

    montant_adhesion = forms.IntegerField(
        required=False,
        min_value=1000,
        label="Frais d’adhésion"
    )

    montant_cotisation = forms.IntegerField(
        required=False,
        min_value=1000,
        label="Cotisation annuelle"
    )

    description = forms.CharField(required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # inputs
        for name in [
            "montant_adhesion",
            "montant_cotisation",
        ]:
            self.fields[name].widget.attrs.update({
                "class": "input input-bordered w-full"
            })

        self.fields["description"].widget.attrs.update({
            "class": "textarea textarea-bordered w-full",
            "rows": 3,
        })

        self.fields["operation"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })

        self.fields["organization"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })

    # ✅ validation intelligente
    def clean(self):
        cleaned = super().clean()

        op = cleaned.get("operation")
        adh = cleaned.get("montant_adhesion")
        cot = cleaned.get("montant_cotisation")

        if op == "ADHESION" and not adh:
            raise forms.ValidationError(
                "Montant adhésion requis."
            )

        if op == "COTISATION" and not cot:
            raise forms.ValidationError(
                "Montant cotisation requis."
            )

        if op == "FULL" and (not adh or not cot):
            raise forms.ValidationError(
                "Adhésion et cotisation requises."
            )

        return cleaned


class CotisationOrganisationForm(PaymentMetadataMixin):

    organization = forms.ModelChoiceField(
        queryset=Organization.objects.filter(est_affilie=True),
        empty_label="Organisation affiliée",
        label="Organisation"
    )

    montant = forms.IntegerField(
        min_value=1000,
        label="Montant cotisation"
    )

    description = forms.CharField(
        required=False,
        label="Description"
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["organization"].widget.attrs.update({
            "class": "select select-bordered w-full"
        })

        self.fields["montant"].widget.attrs.update({
            "class": "input input-bordered w-full"
        })

        self.fields["description"].widget.attrs.update({
            "class": "textarea textarea-bordered w-full",
            "rows": 3
        })

    def clean(self):
        cleaned = super().clean()
        org = cleaned.get("organization")

        if org and not org.est_affilie:
            raise forms.ValidationError(
                "Cette organisation n'est pas encore affiliée."
            )

        return cleaned


