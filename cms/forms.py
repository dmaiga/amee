from django import forms
from cms.models import Mandat, BoardRole, BoardMembership
from memberships.models import Membership
from django.core.exceptions import ValidationError

# ===============================
# Mandat Form
# ===============================
class MandatForm(forms.ModelForm):
    class Meta:
        model = Mandat
        fields = ["nom_fr","nom_en", "date_debut", "date_fin", "actif", "mot_president_fr", "mot_president_en"]
        widgets = {
            "nom_fr": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
            "nom_en": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
            "date_debut": forms.DateInput(attrs={
                "type": "date",
                "class": "input input-bordered w-full"
            }),
            "date_fin": forms.DateInput(attrs={
                "type": "date",
                "class": "input input-bordered w-full"
            }),
            "mot_president_fr": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 5
            }),
            "mot_president_en": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 5
            }),
            "actif": forms.CheckboxInput(attrs={
                "class": "checkbox checkbox-primary"
            }),
        }

# ===============================
# BoardRole Form
# ===============================
class BoardRoleForm(forms.ModelForm):
    class Meta:
        model = BoardRole
        fields = ["titre", "ordre", "actif"]
        widgets = {
            "titre": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
            "ordre": forms.NumberInput(attrs={
                "class": "input input-bordered w-full",
                "min": "0"
            }),
            "actif": forms.CheckboxInput(attrs={
                "class": "checkbox checkbox-primary"
            }),
        }


# ===============================
# BoardMembership Form
# ===============================
from django.utils import timezone

class BoardMembershipForm(forms.ModelForm):

    class Meta:
        model = BoardMembership
        fields = ["membership", "role"]
        widgets = {
            "membership": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),
            "role": forms.Select(attrs={
                "class": "select select-bordered w-full"
            }),
        }

    def __init__(self, *args, **kwargs):
        self.mandat = kwargs.pop("mandat", None)
        super().__init__(*args, **kwargs)

        if not self.mandat and self.instance.pk:
            self.mandat = self.instance.mandat

        today = timezone.now().date()

        queryset = Membership.objects.select_related("user").filter(
            statut="VALIDE",
            date_expiration__gte=today
        )

        self.fields["membership"].queryset = queryset

        # 🔥 Personnalisation affichage
        self.fields["membership"].label_from_instance = self.membership_label


    def membership_label(self, obj):
        user = obj.user
        full_name = f"{user.last_name.upper()} {user.first_name}"
        phone = user.phone or ""
        return f"{full_name} — {phone}"


    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get("role")

        if not self.mandat:
            return cleaned_data

        if role:
            exists = BoardMembership.objects.filter(
                mandat=self.mandat,
                role=role
            ).exclude(pk=self.instance.pk).exists()

            if exists:
                raise ValidationError(
                    "Ce poste est déjà occupé pour ce mandat."
                )

        return cleaned_data
    


from django import forms
from .models import Gallery, Photo, Video
from .video_traitement import traitement_actif
from .videos import analyser

class GalleryForm(forms.ModelForm):
    class Meta:
        model = Gallery
        fields = [
                    'title_fr', 'title_en', 
                    'description_fr', 'description_en', 
                    'cover_image', 'publie', 'is_featured'
                ]
        
        widgets = {
            "title_fr": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
            "title_en": forms.TextInput(attrs={
                "class": "input input-bordered w-full"
            }),
           

            "description_fr": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 3
            }),
            "description_en": forms.Textarea(attrs={
                "class": "textarea textarea-bordered w-full",
                "rows": 3
            }),
            "cover_image": forms.ClearableFileInput(attrs={
                "class": "file-input file-input-bordered w-full"
            }),
            "is_featured": forms.CheckboxInput(attrs={
                "class": "toggle toggle-success",
                
            }),
            "publie": forms.CheckboxInput(attrs={"class": "toggle toggle-primary"}),

        }

  

class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*'
        }))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result

class VideoForm(forms.ModelForm):
    """Une vidéo par lien (YouTube, Vimeo, Google Drive) ou par fichier (MP4, WebM). La galerie est facultative."""

    titre_obligatoire = True

    class Meta:
        model = Video
        fields = ["titre", "description", "lien", "fichier", "gallery", "a_la_une", "est_couverture", "publie"]
        widgets = {
            "titre": forms.TextInput(attrs={"placeholder": "Titre de la vidéo", "class": "input input-bordered w-full"}),
            "description": forms.Textarea(attrs={"rows": 3, "class": "textarea textarea-bordered w-full"}),
            "lien": forms.URLInput(attrs={"placeholder": "https://www.youtube.com/watch?v=…", "class": "input input-bordered w-full"}),
            "a_la_une": forms.CheckboxInput(attrs={"class": "toggle toggle-primary"}),
            "est_couverture": forms.CheckboxInput(attrs={"class": "checkbox checkbox-sm"}),
            "publie": forms.CheckboxInput(attrs={"class": "toggle toggle-success"}),
            "fichier": forms.ClearableFileInput(attrs={"accept": "video/mp4,video/webm,.mp4,.webm", "class": "file-input file-input-bordered w-full"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._fichier_avant = self.instance.fichier.name if self.instance.pk and self.instance.fichier else ""
        self.fields["titre"].required = self.titre_obligatoire
        if "gallery" in self.fields:
            self.fields["gallery"].queryset = Gallery.objects.all()
            self.fields["gallery"].empty_label = "Aucune (vidéo seule)"

    def clean(self):
        donnees = super().clean()
        lien = (donnees.get("lien") or "").strip()
        fichier = donnees.get("fichier")
        if self.errors:
            return donnees
        if bool(lien) == bool(fichier):
            raise forms.ValidationError("Indiquez soit un lien, soit un fichier vidéo (pas les deux, pas aucun).")
        if lien:
            try:
                donnees["lien"] = analyser(lien)["lien"]
            except ValueError as erreur:
                self.add_error("lien", str(erreur))
        if "gallery" in self.fields and donnees.get("est_couverture") and not donnees.get("gallery"):
            self.add_error("est_couverture", "Choisissez d'abord une galerie pour en faire la couverture.")
        return donnees

    def save(self, commit=True):
        video = super().save(commit=False)
        nouveau = video.fichier and not video.fichier._committed
        if nouveau and traitement_actif():
            # Le fichier envoyé attend dans la zone privée; la version convertie le remplacera.
            video.source = video.fichier.file
            video.fichier = self._fichier_avant
            video.statut_traitement = Video.ATTENTE
            video.erreur_traitement = ""
        elif nouveau:
            video.statut_traitement = Video.PRET     # sans ffmpeg: publiée telle quelle
        if video.lien:
            video.statut_traitement = Video.PRET
        if commit:
            video.save()
            self.save_m2m()
        return video


class GalleryVideoForm(VideoForm):
    """Ajout rapide depuis la fiche d'une galerie (la galerie est déjà connue)."""

    titre_obligatoire = False

    class Meta(VideoForm.Meta):
        fields = ["titre", "lien", "fichier", "a_la_une", "est_couverture"]
        widgets = {**VideoForm.Meta.widgets, "titre": forms.TextInput(attrs={"placeholder": "Titre (facultatif)", "class": "input input-bordered w-full"})}


class PhotoForm(forms.ModelForm):
    images = MultipleFileField(
        required=True,
        label="Images",
        help_text="Sélectionnez une ou plusieurs images. Maintenez Ctrl/Cmd pour en sélectionner plusieurs."
    )

    class Meta:
        model = Photo
        fields = [ 'gallery', 'is_standalone']
        widgets = {
          
            'gallery': forms.Select(attrs={'class': 'form-control'}),
            'is_standalone': forms.CheckboxInput(attrs={'class': 'form-check-input'})
        }
        help_texts = {
            'title': 'Si vide, le nom du fichier sera utilisé comme titre',
            'is_standalone': 'Cocher si ces photos ne doivent pas être associées à une galerie'
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filtrer les galeries disponibles
        self.fields['gallery'].queryset = Gallery.objects.all()
        self.fields['gallery'].required = False
        
        # Réorganiser l'ordre des champs
        self.order_fields(['images', 'gallery', 'is_standalone'])

    def clean(self):
        cleaned_data = super().clean()
        gallery = cleaned_data.get('gallery')
        is_standalone = cleaned_data.get('is_standalone')
        
        # Validation: une photo ne peut pas être à la fois dans une galerie et standalone
        if gallery and is_standalone:
            raise forms.ValidationError(
                "Une photo ne peut pas être à la fois dans une galerie et indépendante."
            )
        
        return cleaned_data
