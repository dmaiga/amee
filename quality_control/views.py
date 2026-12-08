"""Signalements déposés par les pourvoyeurs et les consultants d'une collaboration."""
from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render

from interactions.models import ContactRequest
from quality_control import signalements
from quality_control.models import Signalement


class SignalementForm(forms.Form):
    categorie = forms.ChoiceField(label="Nature du problème", choices=Signalement.CATEGORIES)
    description = forms.CharField(
        label="Ce qui s'est passé", max_length=3000, widget=forms.Textarea(attrs={"rows": 7}),
        help_text="Décrivez les faits précisément (dates, échanges, livrables concernés). Minimum 20 caractères.",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["categorie"].widget.attrs["class"] = "select select-bordered w-full"
        self.fields["description"].widget.attrs["class"] = "textarea textarea-bordered w-full"


def _base_template(user):
    return "base_pourvoyeur.html" if user.role == "POURVOYEUR" else "base_espace.html"


def _acces(user):
    if user.role not in ("POURVOYEUR", "CONSULTANT") or not (user.is_active and user.is_active_account):
        raise PermissionDenied


@login_required
def nouveau(request, contact_id):
    _acces(request.user)
    contact = get_object_or_404(ContactRequest.objects.select_related("mission", "pourvoyeur", "consultant"), pk=contact_id)
    if not signalements.peut_signaler(request.user, contact):
        raise PermissionDenied

    form = SignalementForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            signalements.creer_signalement(
                request.user, contact, form.cleaned_data["categorie"], form.cleaned_data["description"]
            )
        except signalements.SignalementImpossible as erreur:
            messages.error(request, str(erreur))
        else:
            messages.success(request, "Votre signalement a été transmis au Bureau. Il sera examiné avec discrétion.")
            return redirect("signalement_liste")

    return render(request, "quality_control/signalement_nouveau.html", {
        "base_template": _base_template(request.user), "form": form, "contact": contact,
    })


@login_required
def liste(request):
    _acces(request.user)
    lignes = [
        {"signalement": s, "statut": signalements.statut_pour_auteur(s)}
        for s in Signalement.objects.filter(auteur=request.user)
        .select_related("contact_request__mission", "incident")
    ]
    return render(request, "quality_control/signalement_liste.html", {
        "base_template": _base_template(request.user), "lignes": lignes,
    })
