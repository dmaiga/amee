from django import forms

from amee import uploads


class MessageForm(forms.Form):
    texte = forms.CharField(
        label="Message", required=False, max_length=5000,
        widget=forms.Textarea(attrs={"rows": 3, "class": "textarea textarea-bordered w-full",
                                     "placeholder": "Votre message"}),
    )
    fichier = forms.FileField(
        label="Pièce jointe", required=False,
        validators=[uploads.UploadValidator(uploads.MESSAGERIE)],
        widget=forms.ClearableFileInput(attrs={
            "class": "file-input file-input-bordered file-input-sm w-full",
            "accept": ".pdf,.jpg,.jpeg,.png,.webp",
            "data-max-mb": str(uploads.max_mb(uploads.MESSAGERIE)),
        }),
        help_text=f"PDF ou image (JPG, PNG, WebP), {uploads.max_mb(uploads.MESSAGERIE)} Mo maximum.",
    )

    def clean(self):
        cleaned = super().clean()
        if not self.errors and not (cleaned.get("texte") or "").strip() and not cleaned.get("fichier"):
            raise forms.ValidationError("Écrivez un message ou joignez un fichier.")
        return cleaned
