"""Vues du backoffice pour ce domaine."""
"""Vues HTTP du backoffice AMEE."""

from amee.access import area_required
from django.views.decorators.http import require_POST
from django import forms
from django.contrib import messages
from django.db.models import Max, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from backoffice.forms import DateAffiliationOrganisationForm, OrganizationForm, PaiementCreationOrganisationForm
from cms.forms import BoardMembershipForm, BoardRoleForm, MandatForm
from cms.models import BoardMembership, BoardRole, Mandat
from organizations.models import Organization
from web_public.models import ParametresAssociation
from tresorerie.services import TresorerieService


@area_required("bureau")
def organisations_list(request):

    filtre = request.GET.get("statut")

    organisations = (
        Organization.objects
        .annotate(
            derniere_cotisation=Max(
                "transactions__date_transaction",
                filter=Q(
                    transactions__categorie="COTISATION_ORG",
                    transactions__statut="VALIDEE"
                )
            )
        )
    )

    today = timezone.now().date()

    # 🔎 filtres simples
    if filtre == "actifs":
        organisations = organisations.filter(
            date_expiration__gte=today
        )

    elif filtre == "expires":
        organisations = organisations.filter(
            date_expiration__lt=today
        )

    elif filtre == "non_affilies":
        organisations = organisations.filter(est_affilie=False)

    from portals.listes import pagine

    filtres = {"actifs": "À jour", "expires": "Expirés", "non_affilies": "Non affiliés"}
    if filtre not in filtres:
        filtre = ""
    organisations = organisations.order_by("nom")
    page = pagine(request, organisations)

    return render(
        request,
        "backoffice/organisations/organisations_list.html",
        {
            "organisations": list(page),
            "page_obj": page,
            "filtre": filtre,
            "filtres": filtres,
            "aujourdhui": today,
            "reinitialiser": request.path,
        },
    )

@area_required("bureau")
def organisation_detail(request, organisation_id):

    organisation = get_object_or_404(
        Organization.objects.prefetch_related("transactions"),
        pk=organisation_id
    )

    date_form = DateAffiliationOrganisationForm(
        request.POST or None, instance=organisation,
    )
    if request.method == "POST":
        if date_form.is_valid():
            organisation.date_affiliation = date_form.cleaned_data["date_affiliation"]
            organisation.date_affiliation_verifiee = bool(organisation.date_affiliation)
            organisation.save(update_fields=["date_affiliation", "date_affiliation_verifiee"])
            messages.success(request, "Date d'affiliation enregistrée.")
            return redirect("bo_organisation_detail", organisation_id=organisation.pk)

    transactions = organisation.transactions.order_by("-date_transaction")[:10]

    return render(
        request,
        "backoffice/organisations/organisation_detail.html",
        {
            "organisation": organisation,
            "date_form": date_form,
            "transactions": transactions,
            "today": timezone.now().date(),
        }
    )

@require_POST
@area_required("bureau")
def organisation_basculer_actif(request, organisation_id):
    """Suspend un bureau (il n'apparaît plus comme actif) ou le réactive."""
    organisation = get_object_or_404(Organization, pk=organisation_id)
    organisation.est_actif = not organisation.est_actif
    organisation.save(update_fields=["est_actif"])
    messages.success(request, "Bureau réactivé." if organisation.est_actif else "Bureau suspendu.")
    return redirect("bo_organisation_detail", organisation_id=organisation.pk)


@area_required("bureau")
def organisation_form(request, organisation_id=None):

    organisation = None

    if organisation_id:
        organisation = get_object_or_404(
            Organization,
            pk=organisation_id
        )

    if request.method == "POST":

        org_form = OrganizationForm(
            request.POST,
            request.FILES,
            instance=organisation
        )

        paiement_form = PaiementCreationOrganisationForm(request.POST)

        if organisation is not None and org_form.is_valid():
            organisation = org_form.save()
            messages.success(request, "Bureau mis à jour.")
            return redirect("bo_organisation_detail", organisation_id=organisation.pk)

        if organisation is None and org_form.is_valid() and paiement_form.is_valid():

            organisation = org_form.save()

            op = paiement_form.cleaned_data["operation"]
            adh = paiement_form.cleaned_data["montant_adhesion"]
            cot = paiement_form.cleaned_data.get("montant_cotisation")
            description = paiement_form.cleaned_data.get("description")

            try:

                if op == "FULL":

                    TresorerieService.enroller_organisation(
                        user=request.user,
                        organization=organisation,
                        montant_enrolement=adh,
                        montant_cotisation=cot,
                        description=description,
                    )

                elif op == "ADHESION":

                    TresorerieService.enroller_organisation(
                        user=request.user,
                        organization=organisation,
                        montant_enrolement=adh,
                        description=description,
                    )

                messages.success(
                    request,
                    "Organisation créée et paiement enregistré."
                )

                return redirect("bo_enrolement_dashboard")

            except ValueError as e:
                messages.error(request, str(e))

    else:
        org_form = OrganizationForm(instance=organisation)
        paiement_form = PaiementCreationOrganisationForm()

    return render(
        request,
        "backoffice/organisations/organisation_form.html",
        {
            "form": org_form,
            "paiement_form": paiement_form,
            "organisation": organisation,
        }
    )

@area_required("bureau")
def mandat_list(request):
    mandats = Mandat.objects.all().order_by("-date_debut")
    return render(request, "backoffice/gouvernance/mandat_list.html", {"mandats": mandats})

@area_required("bureau")
def mandat_form(request, pk=None):
    instance = get_object_or_404(Mandat, pk=pk) if pk else None
    
    form = MandatForm(request.POST or None, instance=instance)

    if request.method == "POST":
        if form.is_valid():
            form.save()
            return redirect("mandat_list")

    return render(request, "backoffice/gouvernance/mandat_form.html", {
        "form": form,
        "mandat": instance 
    })

@area_required("bureau")
def mandat_detail(request, pk):
    mandat = get_object_or_404(Mandat, pk=pk)

    membres = BoardMembership.objects.filter(
        mandat=mandat
    ).select_related("membership__user", "role")

    return render(request, "backoffice/gouvernance/mandat_detail.html", {
        "mandat": mandat,
        "membres": membres
    })

@require_POST
@area_required("bureau")
def mandat_approuver_mot(request, pk):
    mandat = get_object_or_404(Mandat, pk=pk)
    if not (mandat.mot_president_fr or mandat.mot_president_en or mandat.mot_president):
        messages.error(request, "Renseignez le mot du président avant de le valider.")
    else:
        mandat.mot_president_approuve = True
        mandat.mot_president_approuve_par = request.user
        mandat.mot_president_approuve_le = timezone.now()
        mandat.save(update_fields=[
            "mot_president_approuve", "mot_president_approuve_par", "mot_president_approuve_le",
        ])
        messages.success(request, "Le mot du président est validé pour publication.")
    return redirect("mandat_detail", pk=pk)

@area_required("bureau")
def mandat_toggle(request, pk):
    mandat = get_object_or_404(Mandat, pk=pk)
    
    # Inversion du statut
    mandat.actif = not mandat.actif
    
    try:
        # On force la sauvegarde du champ spécifique
        mandat.save(update_fields=['actif']) 
        messages.success(request, f"Le mandat est désormais {'actif' if mandat.actif else 'clôturé'}.")
    except Exception as e:
        messages.error(request, f"Erreur lors de la mise à jour : {str(e)}")

    return redirect("mandat_list")

@area_required("bureau")
def boardmembership_add(request, mandat_id):
    mandat = get_object_or_404(Mandat, pk=mandat_id)

    form = BoardMembershipForm(request.POST or None, mandat=mandat)

    if form.is_valid():
        instance = form.save(commit=False)
        instance.mandat = mandat
        instance.save()
        return redirect("mandat_detail", pk=mandat.id)

    return render(request, "backoffice/gouvernance/boardmembership_form.html", {
        "form": form,
        "mandat": mandat
    })

@area_required("bureau")
def boardmembership_update(request, pk):
    membership = get_object_or_404(BoardMembership, pk=pk)

    form = BoardMembershipForm(request.POST or None, instance=membership)

    if form.is_valid():
        form.save()
        return redirect("mandat_detail", pk=membership.mandat.id)

    return render(request, "backoffice/gouvernance/boardmembership_form.html",
     {
        "form": form,
        "mandat": membership.mandat
    })

@area_required("bureau")
def boardmembership_delete(request, pk):
    membership = get_object_or_404(BoardMembership, pk=pk)
    mandat_id = membership.mandat.id

    if request.method == "POST":
        membership.delete()
        return redirect("mandat_detail", pk=mandat_id)

    return render(request, "backoffice/gouvernance/confirm_delete.html", {
        "membership": membership
    }) 

@area_required("bureau")
def boardrole_list(request):
    roles = BoardRole.objects.all()
    return render(request, "backoffice/gouvernance/boardrole_list.html", {
        "roles": roles
    })

@area_required("bureau")
def boardrole_create(request):
    form = BoardRoleForm(request.POST or None)

    if form.is_valid():
        form.save()
        return redirect("boardrole_list")

    return render(request, "backoffice/gouvernance/boardrole_form.html", {
        "form": form,
        "title": "Créer une fonction"
    })

@area_required("bureau")
def boardrole_update(request, pk):
    role = get_object_or_404(BoardRole, pk=pk)
    form = BoardRoleForm(request.POST or None, instance=role)

    if form.is_valid():
        form.save()
        return redirect("boardrole_list")

    return render(request, "backoffice/gouvernance/boardrole_form.html", {
        "form": form,
        "title": "Modifier la fonction"
    })

@area_required("bureau")
def boardrole_toggle(request, pk):
    role = get_object_or_404(BoardRole, pk=pk)
    role.actif = not role.actif
    role.save()
    return redirect("boardrole_list")

class ParametresForm(forms.ModelForm):
    class Meta:
        model = ParametresAssociation
        exclude = ["modifie_le"]
        widgets = {
            "adresse": forms.Textarea(attrs={"rows": 3}),
            "contact_copie_emails": forms.Textarea(attrs={"rows": 3, "placeholder": "prenom.nom@exemple.org"}),
            "date_creation": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
        }

    def clean_whatsapp(self):
        from django.core.exceptions import ValidationError

        chiffres = "".join(c for c in self.cleaned_data.get("whatsapp", "") if c.isdigit())
        if chiffres and not 8 <= len(chiffres) <= 15:
            raise ValidationError("Numéro invalide : indiquez l'indicatif du pays puis le numéro (ex. 22376560306).")
        return chiffres

    def clean_contact_copie_emails(self):
        from django.core.exceptions import ValidationError
        from django.core.validators import validate_email

        brut = self.cleaned_data.get("contact_copie_emails", "")
        for morceau in brut.replace(";", ",").replace("\n", ",").split(","):
            adresse = morceau.strip()
            if adresse:
                try:
                    validate_email(adresse)
                except ValidationError:
                    raise ValidationError(f"« {adresse} » n'est pas une adresse e-mail valide.")
        return brut

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            if isinstance(champ.widget, forms.CheckboxInput):
                classe = "checkbox checkbox-primary"
            else:
                classe = "textarea textarea-bordered w-full" if isinstance(champ.widget, forms.Textarea) else "input input-bordered w-full"
            champ.widget.attrs["class"] = classe

# Trois familles (accordéons), chacune avec ses rubriques : (titre, aide, [champs])
FAMILLES_PARAMETRES = [
    ("Association et site", "Coordonnées, réseaux sociaux, WhatsApp et protection des données.", [
        ("Coordonnées", "Pied de page, page Contact, e-mails.",
         ["adresse", "telephone", "telephone_href", "email", "recepisse", "date_creation"]),
        ("Réseaux sociaux et WhatsApp",
         "Seuls les réseaux renseignés s'affichent (en icônes, dans le pied de page). Le numéro WhatsApp active le bouton flottant.",
         ["linkedin", "facebook", "youtube", "instagram", "x_twitter", "whatsapp"]),
        ("Protection des données", "", ["apdp_recepisse"]),
    ]),
    ("E-mails", "Copie des messages de contact et rythme d'envoi.", [
        ("Copie des messages de contact",
         "Chaque message du formulaire de contact part à l'adresse de contact ; ces personnes en reçoivent une copie cachée.",
         ["contact_copie_active", "contact_copie_emails"]),
        ("Envoi des e-mails",
         "Les e-mails partent progressivement, par petits groupes, sans dépasser le nombre par heure fixé par l'hébergeur.",
         ["courrier_taille_lot", "courrier_plafond_heure"]),
    ]),
    ("Tarifs et durées", "Tarifs affichés, durées de conservation et limites.", [
        ("Tarifs (FCFA)", "Affichés sur le site (page Devenir membre, FAQ). La trésorerie saisit les montants réellement encaissés.",
         ["frais_adhesion", "cotisation_annuelle", "cotisation_bureau_etude"]),
        ("Durées de conservation (mois / jours)",
         "Au-delà de ces durées, les données sont supprimées automatiquement. Ces durées sont affichées dans la politique de confidentialité.",
         ["conservation_messages_mois", "conservation_tickets_mois", "conservation_incidents_sans_suite_mois",
          "conservation_incidents_sanction_mois", "conservation_notifications_mois", "conservation_contacts_mois",
          "conservation_courrier_jours", "conservation_courrier_echec_jours"]),
        ("Réseau de contacts", "", ["max_demandes_contact_en_attente", "delai_nouvelle_demande_jours"]),
    ]),
]


@area_required("parametres")
def parametres_association(request):
    from web_public.models import QuestionFrequente

    parametres = ParametresAssociation.charger()
    form = ParametresForm(request.POST or None, instance=parametres)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Paramètres enregistrés: le site public les affiche aussitôt.")
        return redirect("bo_parametres")

    familles = []
    for titre, aide, rubriques in FAMILLES_PARAMETRES:
        rubriques_liees = [{"titre": t, "aide": a, "champs": [form[nom] for nom in noms]} for t, a, noms in rubriques]
        a_une_erreur = any(champ.errors for r in rubriques_liees for champ in r["champs"])
        familles.append({"titre": titre, "aide": aide, "rubriques": rubriques_liees, "ouverte": a_une_erreur})
    if familles and not any(f["ouverte"] for f in familles):
        familles[0]["ouverte"] = True
    return render(request, "backoffice/parametres/form.html", {
        "form": form, "familles": familles,
        "copies_actives": bool(parametres.contact_copies), "nb_copies": len(parametres.contact_copies),
        "nb_copies_saisies": len(ParametresAssociation(contact_copie_active=True, contact_copie_emails=parametres.contact_copie_emails).contact_copies),
        "nb_questions": QuestionFrequente.objects.count(),
        "nb_questions_actives": QuestionFrequente.objects.filter(actif=True).count(),
    })


@area_required("parametres")
def questions_frequentes(request):
    """Une seule page pour toute la FAQ : modifier, réordonner, masquer, supprimer, ajouter."""
    from django.forms import modelformset_factory

    from web_public.models import QuestionFrequente

    Ensemble = modelformset_factory(
        QuestionFrequente, fields=["question", "reponse", "ordre", "actif"], extra=1, can_delete=True,
        widgets={
            "question": forms.TextInput(attrs={"class": "input input-bordered w-full"}),
            "reponse": forms.Textarea(attrs={"rows": 3, "class": "textarea textarea-bordered w-full"}),
            "ordre": forms.NumberInput(attrs={"class": "input input-bordered w-24"}),
            "actif": forms.CheckboxInput(attrs={"class": "toggle toggle-success"}),
        },
    )
    ensemble = Ensemble(request.POST or None, queryset=QuestionFrequente.objects.all())
    if request.method == "POST" and ensemble.is_valid():
        ensemble.save()
        messages.success(request, "Questions fréquentes enregistrées: le site public les affiche aussitôt.")
        return redirect("bo_faq")
    return render(request, "backoffice/parametres/faq.html", {"ensemble": ensemble})
