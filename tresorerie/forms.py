from django import forms
from django.contrib.auth import get_user_model
from organizations.models import Organization
from .models import PaymentOperation
User = get_user_model()

INPUT = "input input-bordered w-full"
SELECT = "select select-bordered w-full"
TEXTAREA = "textarea textarea-bordered w-full"


class PaymentMetadataMixin(forms.Form):
    mode_paiement = forms.ChoiceField(
        label="Moyen de paiement",
        choices=[("", "Non précisé"), *PaymentOperation.MODE_CHOICES],
        required=False,
        widget=forms.Select(attrs={"class": SELECT}),
    )
    reference_externe = forms.CharField(
        label="Référence du reçu ou du transfert",
        max_length=120,
        required=False,
        widget=forms.TextInput(attrs={"class": INPUT}),
    )
class EnrolementPaiementForm(PaymentMetadataMixin):

    OPERATION_CHOICES = (
        ("FULL", "Adhésion + Cotisation"),
        ("ADHESION", "Adhésion seule"),
        ("COTISATION", "Cotisation seule"),
    )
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
    

    eligibilite_option = forms.ChoiceField(choices=ELIGIBILITE, label="Condition d'éligibilité")
    cv_document = forms.FileField(required=False, label="CV du membre")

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
        label="Diplôme (scan ou PDF)"
    )
    email = forms.EmailField(
        label="Adresse e-mail",
        widget=forms.EmailInput(attrs={"class": INPUT})
    )

    first_name = forms.CharField(
        label="Prénom",
        max_length=120,
        widget=forms.TextInput(attrs={"class": INPUT})
    )

    last_name = forms.CharField(
        label="Nom",
        max_length=120,
        widget=forms.TextInput(attrs={"class": INPUT})
    )

    phone = forms.CharField(
        label="Téléphone",
        required=False,
        widget=forms.TextInput(attrs={"class": INPUT})
    )

    organization = forms.ModelChoiceField(
        queryset=Organization.objects.filter(est_actif=True),
        label="Bureau d'études ou organisation",
        required=False,
        empty_label="Membre individuel",
        widget=forms.Select(attrs={
            "class": "select select-bordered w-full"
        })
    )

    operation = forms.ChoiceField(
        label="Type d'opération",
        choices=OPERATION_CHOICES,
        widget=forms.Select(attrs={"class": SELECT})
    )

    montant_adhesion = forms.DecimalField(
        label="Montant de l'adhésion (FCFA)",
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={"class": INPUT})
    )

    montant_cotisation = forms.DecimalField(
        label="Montant de la cotisation (FCFA)",
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={"class": INPUT})
    )

    description = forms.CharField(
        label="Description",
        required=False,
        widget=forms.Textarea(attrs={"class": TEXTAREA, "rows": 3})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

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

class PaiementSimpleForm(PaymentMetadataMixin):

    email = forms.ChoiceField(label="Membre", choices=())

    montant = forms.IntegerField(min_value=1000, label="Montant de la cotisation (FCFA)")

    description = forms.CharField(required=False, label="Description")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from memberships.models import Membership

        membres = (
            Membership.objects.select_related("user").order_by("user__last_name", "user__first_name")
        )
        choix = [("", "Choisir un membre")]
        vus = set()
        for adhesion in membres:
            u = adhesion.user
            if u.email in vus:
                continue
            vus.add(u.email)
            nom = f"{u.last_name.upper()} {u.first_name}".strip()
            choix.append((u.email, f"{nom} — {u.email}" if nom else u.email))
        self.fields["email"].choices = choix
        self.fields["description"].widget = forms.Textarea(attrs={"rows": 3})


class DepenseForm(PaymentMetadataMixin):
    CATEGORIES = [
        ("FONCTIONNEMENT", "Frais de fonctionnement"),
        ("ACHAT", "Achat de matériel"),
        ("FORMATION", "Formation"),
        ("EVENEMENT", "Organisation d'événement"),
    ]
    categorie = forms.ChoiceField(label="Catégorie", choices=CATEGORIES)
    montant = forms.IntegerField(label="Montant (FCFA)", min_value=1)
    description = forms.CharField(
        label="Description", required=False, widget=forms.Textarea(attrs={"rows": 3}),
    )


class ActivationDigitaleForm(PaymentMetadataMixin):

    montant_adhesion = forms.DecimalField(
        min_value=0,
        label="Montant adhésion",
        widget=forms.NumberInput(attrs={
            "class": "input input-bordered w-full"
        })
    )

    montant_cotisation = forms.DecimalField(
        min_value=0,
        label="Montant cotisation",
        widget=forms.NumberInput(attrs={
            "class": "input input-bordered w-full"
        })
    )

    description = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            "class": "textarea textarea-bordered w-full",
            "rows": 3
        })
    )
