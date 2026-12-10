"""Mise en avant d'un contenu dans la lettre d'information.

Le Bureau choisit un ou plusieurs contenus (même anciens), écrit un mot d'introduction, s'envoie un test, puis
lance l'envoi : un premier lot part tout de suite, le reste suit au passage de la tâche planifiée, comme les
nouveautés.
"""
from django import forms
from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from amee.access import area_required
from web_public import newsletter
from web_public.models import AbonneNewsletter, EditionNewsletter


def _entier(valeur):
    try:
        return int(valeur)
    except (TypeError, ValueError):
        return None


class MiseEnAvantForm(forms.Form):
    sujet = forms.CharField(
        label="Objet de l'e-mail", max_length=200,
        widget=forms.TextInput(attrs={"class": "input input-bordered w-full"}),
    )
    introduction = forms.CharField(
        label="Mot d'introduction", required=False,
        widget=forms.Textarea(attrs={"rows": 5, "class": "textarea textarea-bordered w-full"}),
        help_text="Quelques lignes placées avant les contenus (facultatif).",
    )
    articles = forms.MultipleChoiceField(label="Actualités", required=False, widget=forms.CheckboxSelectMultiple)
    offres = forms.MultipleChoiceField(label="Opportunités", required=False, widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, articles_demandes=(), offres_demandees=(), **kwargs):
        super().__init__(*args, **kwargs)
        articles, offres = newsletter.choix_publications(inclure_articles=articles_demandes, inclure_offres=offres_demandees)
        self.fields["articles"].choices = [(str(pk), f"{titre} ({date:%d/%m/%Y})") for pk, titre, date in articles]
        self.fields["offres"].choices = [(str(pk), f"{titre} ({date:%d/%m/%Y})") for pk, titre, date in offres]

    def clean(self):
        donnees = super().clean()
        if self.errors:
            return donnees
        if not donnees.get("articles") and not donnees.get("offres"):
            raise forms.ValidationError("Cochez au moins un contenu à mettre en avant.")
        return donnees


def _enregistrer(form, edition, utilisateur):
    donnees = form.cleaned_data
    if edition is None:
        edition = EditionNewsletter(origine=EditionNewsletter.MANUELLE, periode_debut=timezone.now(), cree_par=utilisateur)
    edition.sujet = donnees["sujet"]
    edition.introduction = donnees["introduction"].strip()
    edition.articles_choisis = [int(i) for i in donnees["articles"]]
    edition.offres_choisies = [int(i) for i in donnees["offres"]]
    newsletter.composer_mise_en_avant(edition)
    edition.save()
    return edition


@area_required("bureau")
def mise_en_avant_form(request, pk=None):
    edition = get_object_or_404(EditionNewsletter, pk=pk, origine=EditionNewsletter.MANUELLE) if pk else None
    if edition and edition.etat != EditionNewsletter.BROUILLON:
        return redirect("bo_mise_en_avant_detail", pk=edition.pk)

    initial, demandes_a, demandes_o = None, [], []
    if edition:
        initial = {"sujet": edition.sujet, "introduction": edition.introduction,
                   "articles": [str(i) for i in edition.articles_choisis], "offres": [str(i) for i in edition.offres_choisies]}
        demandes_a, demandes_o = edition.articles_choisis, edition.offres_choisies
    else:   # depuis la fiche d'un contenu : ?article=12 ou ?offre=3
        article, offre = _entier(request.GET.get("article")), _entier(request.GET.get("offre"))
        demandes_a, demandes_o = [article] if article else [], [offre] if offre else []
        if demandes_a or demandes_o:
            initial = {"articles": [str(i) for i in demandes_a], "offres": [str(i) for i in demandes_o]}
    form = MiseEnAvantForm(request.POST or None, initial=initial, articles_demandes=demandes_a, offres_demandees=demandes_o)
    if request.method == "POST" and form.is_valid():
        edition = _enregistrer(form, edition, request.user)
        messages.success(request, "Brouillon enregistré. Envoyez-vous un test avant de lancer l'envoi.")
        return redirect("bo_mise_en_avant_detail", pk=edition.pk)
    return render(request, "backoffice/newsletter/mise_en_avant_form.html", {"form": form, "edition": edition})


@area_required("bureau")
def mise_en_avant_detail(request, pk):
    edition = get_object_or_404(EditionNewsletter, pk=pk)
    abonnes = AbonneNewsletter.objects.filter(statut="CONFIRME").count()
    envoyes = edition.envois.count()
    return render(request, "backoffice/newsletter/mise_en_avant_detail.html", {
        "edition": edition, "abonnes": abonnes, "envoyes": envoyes, "restants": max(abonnes - envoyes, 0),
        "lot": settings.NEWSLETTER_LOT_MAX,
    })


@require_POST
@area_required("bureau")
def mise_en_avant_action(request, pk):
    edition = get_object_or_404(EditionNewsletter, pk=pk, origine=EditionNewsletter.MANUELLE)
    action = request.POST.get("action")

    if action == "test":
        adresse = request.user.email
        try:
            newsletter.envoyer_test(edition, adresse)
            messages.success(request, f"Message de test envoyé à {adresse}.")
        except Exception:
            messages.error(request, "Le message de test n'a pas pu être envoyé. Réessayez dans un instant.")
    elif action == "envoyer":
        if edition.etat != EditionNewsletter.BROUILLON:
            messages.error(request, "Cet envoi est déjà lancé.")
        elif not AbonneNewsletter.objects.filter(statut="CONFIRME").exists():
            messages.error(request, "Il n'y a aucun abonné à qui envoyer ce message.")
        else:
            envoyes, echecs, restants = newsletter.demander_envoi(edition)
            texte = f"Envoi lancé : {envoyes} e-mail(s) parti(s)"
            if echecs:
                texte += f", {echecs} échec(s) (repris au prochain passage)"
            if restants:
                texte += f". Les {restants} autres partent progressivement, sans rien à faire de votre côté."
            messages.success(request, texte)
    elif action == "supprimer":
        if edition.etat == EditionNewsletter.BROUILLON:
            edition.delete()
            messages.success(request, "Brouillon supprimé.")
            return redirect("bo_newsletter")
        messages.error(request, "Un envoi lancé ne peut plus être supprimé.")
    else:
        messages.error(request, "Action inconnue.")
    return redirect("bo_mise_en_avant_detail", pk=edition.pk)
