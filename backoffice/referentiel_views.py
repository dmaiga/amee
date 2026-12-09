"""Gestion des référentiels du roster (domaines, secteurs, zones, langues, certifications).

L'équipe de gestion ajoute, corrige et désactive les termes sans passer par l'administration technique.
Un terme n'est jamais supprimé : le désactiver le retire des listes proposées, les profils qui l'ont déjà
choisi le gardent. Chaque changement incrémente la version du terme et laisse une trace (journal des
données de profil et journal d'audit).
"""

from collections import OrderedDict

from django import forms
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Count
from django.http import Http404
from django.urls import reverse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from amee.access import area_required
from audit.services import enregistrer_evenement
from roster.models import (
    CatalogProposal,
    Certification,
    ConsultantCertification,
    ConsultantProfile,
    Expertise,
    Langue,
    ProfileDataHistory,
    SecteurActivite,
    ZoneGeographique,
    _snapshot_instance,
)

# Famille -> (libellé, modèle, champs propres à la famille, champ « Autre » du profil, type de proposition ancienne).
FAMILLES = OrderedDict([
    ("domaines", {"titre": "Domaines d'expertise", "singulier": "domaine", "modele": Expertise,
                  "extra": ["parent"], "autres": "domaines_autres", "proposition": "EXPERTISE"}),
    ("secteurs", {"titre": "Secteurs d'activité", "singulier": "secteur", "modele": SecteurActivite,
                  "extra": ["parent"], "autres": "secteurs_autres", "proposition": "SECTEUR"}),
    ("zones", {"titre": "Zones géographiques", "singulier": "zone", "modele": ZoneGeographique,
               "extra": ["type_zone", "code_standard", "parent"], "autres": "zones_autres", "proposition": "GEOGRAPHIE"}),
    ("langues", {"titre": "Langues", "singulier": "langue", "modele": Langue,
                 "extra": [], "autres": None, "proposition": "LANGUE"}),
    ("certifications", {"titre": "Certifications", "singulier": "certification", "modele": Certification,
                        "extra": ["organisme"], "autres": None, "proposition": None}),
])
ONGLET_AUTRES = "autres"


def _url_liste():
    return reverse("bo_referentiels")


def _famille(code):
    famille = FAMILLES.get(code)
    if not famille:
        raise Http404("Famille de référentiel inconnue.")
    return famille


def _texte(valeur):
    return " ".join((valeur or "").split())


def _lignes(valeur):
    return [t for t in (_texte(ligne) for ligne in (valeur or "").splitlines()) if t]


def _code_libre(modele, libelle):
    """Code stable dérivé du libellé, rendu unique."""
    longueur = modele._meta.get_field("code").max_length
    base = slugify(libelle).replace("-", "_")[: longueur - 4].strip("_") or "terme"
    code, n = base, 2
    while modele.objects.filter(code=code).exists():
        code = f"{base}_{n}"
        n += 1
    return code


def _libelle_existe(modele, libelle, sauf_pk=None):
    cible = libelle.casefold()
    return any(
        existant.casefold() == cible
        for pk, existant in modele.objects.values_list("pk", "libelle")
        if pk != sauf_pk
    )


def _enregistrer_trace(terme, *, creation, acteur, motif, avant):
    ProfileDataHistory.enregistrer(
        terme, "CREATION_CATALOGUE" if creation else "MODIFICATION_CATALOGUE",
        acteur=acteur, motif=motif, etat_avant=avant,
    )
    enregistrer_evenement(
        domaine="ROSTER",
        action="referentiel_cree" if creation else "referentiel_modifie",
        objet=terme,
        instantane=_snapshot_instance(terme),
        acteur=acteur,
        motif=motif,
        details={"famille": terme._meta.model_name, "version": terme.version},
    )


class TermeForm(forms.ModelForm):
    """Ajout ou modification d'un terme ; la version est incrémentée dès qu'un champ versionné change."""

    synonymes_texte = forms.CharField(
        label="Synonymes", required=False, widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Un par ligne. Ils aident la recherche, ils ne s'affichent pas dans les listes.",
    )
    motif = forms.CharField(
        label="Motif", widget=forms.Textarea(attrs={"rows": 2}),
        help_text="Pourquoi ajouter, corriger ou désactiver ce terme. Le motif est conservé dans l'historique.",
    )

    def __init__(self, *args, modele, extra, **kwargs):
        self._extra = extra
        super().__init__(*args, **kwargs)
        self.fields["libelle"].label = "Libellé"
        self.fields["definition"].label = "Définition"
        self.fields["definition"].widget = forms.Textarea(attrs={"rows": 2})
        self.fields["est_actif"].label = "Proposé dans les listes"
        self.fields["est_actif"].help_text = "Décochez pour retirer le terme des listes sans l'effacer des profils qui l'ont choisi."
        self.fields["ordre"].label = "Ordre d'affichage"
        if "parent" in self.fields:
            self.fields["parent"].label = "Rattaché à"
            self.fields["parent"].required = False
            self.fields["parent"].queryset = modele.objects.exclude(pk=self.instance.pk).order_by("libelle")
        if "type_zone" in self.fields:
            self.fields["type_zone"].label = "Type de zone"
        if "code_standard" in self.fields:
            self.fields["code_standard"].label = "Code standard (facultatif)"
        if "organisme" in self.fields:
            self.fields["organisme"].label = "Organisme (facultatif)"
        if self.instance.pk:
            self.fields["synonymes_texte"].initial = "\n".join(self.instance.synonymes or [])
        else:
            self.fields["code"].label = "Code"
            self.fields["code"].required = False
            self.fields["code"].help_text = "Laissez vide : il est déduit du libellé. Il ne pourra plus changer."

    def clean_libelle(self):
        libelle = _texte(self.cleaned_data["libelle"])
        if _libelle_existe(self._meta.model, libelle, sauf_pk=self.instance.pk):
            raise ValidationError("Ce terme existe déjà dans la liste.")
        return libelle

    def clean(self):
        cleaned = super().clean()
        cleaned["synonymes"] = _lignes(cleaned.get("synonymes_texte"))
        self.instance.synonymes = cleaned["synonymes"]
        if self.instance.pk and not self.errors:
            precedent = type(self.instance).objects.get(pk=self.instance.pk)
            champs = list(precedent.CHAMPS_VERSIONNES) + [c for c in ("parent_id",) if hasattr(precedent, c)]
            valeurs = dict(cleaned, parent_id=getattr(cleaned.get("parent"), "pk", None))
            modifie = False
            for champ in champs:
                nouveau = valeurs.get(champ, getattr(precedent, champ))
                if getattr(precedent, champ) != nouveau:
                    modifie = True
            self.instance.version = precedent.version + 1 if modifie else precedent.version
        return cleaned

    def _post_clean(self):
        if not self.instance.pk and not self.cleaned_data.get("code"):
            self.instance.code = _code_libre(self._meta.model, self.cleaned_data.get("libelle", ""))
            self.cleaned_data["code"] = self.instance.code
        super()._post_clean()

    class Meta:
        model = Expertise
        fields = ["libelle", "definition", "ordre", "est_actif"]


def _formulaire(famille, *, data=None, instance=None):
    modele, extra = famille["modele"], famille["extra"]
    champs = (["code"] if not (instance and instance.pk) else []) + ["libelle"] + extra + ["definition", "ordre", "est_actif"]
    classe = forms.modelform_factory(modele, form=TermeForm, fields=champs)
    return classe(data, instance=instance, modele=modele, extra=extra)


def _usage(terme):
    """Nombre de déclarations de profils qui ont choisi ce terme."""
    return terme.consultants.count()


def _termes_avec_usage(famille):
    modele = famille["modele"]
    return list(modele.objects.annotate(nb_profils=Count("consultants")).order_by("ordre", "libelle"))


def _saisies_autres():
    """Textes écrits en « Autre », regroupés par texte identique (casse ignorée), plus les propositions en attente."""
    groupes = OrderedDict()

    def ajouter(famille, texte, profil_id, organisme=""):
        cle = (famille, texte.casefold())
        groupe = groupes.setdefault(cle, {
            "famille": famille, "libelle": texte, "profils": set(), "organisme": organisme, "propositions": 0,
        })
        groupe["profils"].add(profil_id)
        if organisme and not groupe["organisme"]:
            groupe["organisme"] = organisme

    for code, famille in FAMILLES.items():
        champ = famille["autres"]
        if not champ:
            continue
        for profil_id, valeur in ConsultantProfile.objects.exclude(**{champ: ""}).values_list("pk", champ):
            for texte in _lignes(valeur):
                ajouter(code, texte, profil_id)
    for ligne in ConsultantCertification.objects.filter(certification__isnull=True).exclude(
        statut_declaration="RETIRE"
    ).exclude(intitule=""):
        ajouter("certifications", _texte(ligne.intitule), ligne.profil_id, _texte(ligne.organisme))

    type_vers_famille = {f["proposition"]: code for code, f in FAMILLES.items() if f["proposition"]}
    for proposition in CatalogProposal.objects.filter(statut="A_EXAMINER").select_related("propose_par"):
        code = type_vers_famille.get(proposition.type_terme)
        texte = _texte(proposition.libelle_propose)
        if not code or not texte:
            continue
        cle = (code, texte.casefold())
        groupe = groupes.setdefault(cle, {
            "famille": code, "libelle": texte, "profils": set(), "organisme": "", "propositions": 0,
        })
        groupe["propositions"] += 1

    lignes = []
    for groupe in groupes.values():
        famille = FAMILLES[groupe["famille"]]
        groupe["titre_famille"] = famille["titre"]
        groupe["nombre_profils"] = len(groupe["profils"])
        groupe["deja_dans_la_liste"] = _libelle_existe(famille["modele"], groupe["libelle"])
        lignes.append(groupe)
    lignes.sort(key=lambda g: (g["deja_dans_la_liste"], -g["nombre_profils"], g["famille"], g["libelle"].casefold()))
    return lignes


@area_required("parametres")
def referentiels(request):
    onglet = request.GET.get("famille", "domaines")
    contexte = {
        "familles": [(code, f["titre"]) for code, f in FAMILLES.items()],
        "onglet": onglet,
        "onglet_autres": ONGLET_AUTRES,
    }
    saisies = _saisies_autres()
    contexte["nb_saisies_a_voir"] = sum(1 for s in saisies if not s["deja_dans_la_liste"])
    if onglet == ONGLET_AUTRES:
        contexte["saisies"] = saisies
    else:
        famille = _famille(onglet)
        recherche = _texte(request.GET.get("q"))
        termes = _termes_avec_usage(famille)
        if recherche:
            cible = recherche.casefold()
            termes = [t for t in termes if cible in t.libelle.casefold() or cible in t.code]
        contexte.update({"famille": famille, "termes": termes, "recherche": recherche})
    return render(request, "backoffice/roster/referentiels.html", contexte)


@area_required("parametres")
def referentiel_terme(request, famille_code, terme_id=None):
    famille = _famille(famille_code)
    modele = famille["modele"]
    terme = get_object_or_404(modele, pk=terme_id) if terme_id else None
    creation = terme is None
    form = _formulaire(famille, data=request.POST or None, instance=terme)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            avant = _snapshot_instance(modele.objects.get(pk=terme.pk)) if terme else {}
            objet = form.save()
            _enregistrer_trace(objet, creation=creation, acteur=request.user,
                               motif=form.cleaned_data["motif"].strip(), avant=avant)
        messages.success(request, f"« {objet.libelle} » est enregistré (version {objet.version}).")
        return redirect(f"{_url_liste()}?famille={famille_code}")
    return render(request, "backoffice/roster/referentiel_form.html", {
        "form": form, "famille": famille, "famille_code": famille_code, "terme": terme,
        "nb_profils": _usage(terme) if terme else 0,
    })


@area_required("parametres")
@require_POST
def referentiel_creer_depuis_autre(request):
    """Ajoute au référentiel un texte écrit en « Autre » ; les anciennes propositions identiques sont closes."""
    famille_code = request.POST.get("famille", "")
    famille = _famille(famille_code)
    modele = famille["modele"]
    libelle = _texte(request.POST.get("libelle"))[:160]
    retour = f"{_url_liste()}?famille={ONGLET_AUTRES}"
    if not libelle:
        messages.error(request, "Le texte à ajouter est vide.")
        return redirect(retour)
    if _libelle_existe(modele, libelle):
        messages.info(request, f"« {libelle} » est déjà dans la liste.")
        return redirect(retour)
    champs = {"libelle": libelle, "code": _code_libre(modele, libelle), "est_actif": True}
    if modele is ZoneGeographique:
        champs["type_zone"] = "ZONE"
    if modele is Certification:
        champs["organisme"] = _texte(request.POST.get("organisme"))[:160]
    motif = "Créé depuis les saisies en « Autre »."
    with transaction.atomic():
        terme = modele(**champs)
        terme.full_clean()
        terme.save()
        _enregistrer_trace(terme, creation=True, acteur=request.user, motif=motif, avant={})
        if famille["proposition"]:
            for proposition in CatalogProposal.objects.filter(statut="A_EXAMINER", type_terme=famille["proposition"]):
                if _texte(proposition.libelle_propose).casefold() == libelle.casefold():
                    proposition.examiner("ACCEPTEE", request.user, motif, cible=terme)
    suite = " Pensez à préciser son type." if modele is ZoneGeographique else ""
    messages.success(request, f"« {libelle} » est ajouté à la liste.{suite}")
    return redirect(retour)
