from django import forms
from quality_control.models import Feedback


class FeedbackForm(forms.ModelForm):
    NOTES = [(1, "Insuffisant"), (2, "Passable"), (3, "Correct"), (4, "Bon"), (5, "Excellent")]

    class Meta:
        model = Feedback
        fields = [
            "note",
            "commentaire",
        ]

        widgets = {
            "commentaire": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["note"].label = "Note"
        self.fields["note"].error_messages["required"] = "Choisissez une note de 1 à 5."
        self.fields["note"].error_messages["invalid"] = "Choisissez une note de 1 à 5."
        self.fields["commentaire"].label = "Commentaire"

    def clean_note(self):
        note = self.cleaned_data["note"]
        if note not in dict(self.NOTES):
            raise forms.ValidationError("Choisissez une note de 1 à 5.")
        return note
