from django.contrib import messages
from django.core.exceptions import ValidationError
from django import forms
from django.contrib import admin
from django.db import transaction
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import path, reverse
from django.utils.html import format_html
from roster.models import (
    CatalogProposal,
    ConsultantExpertise,
    ConsultantLangue,
    ConsultantProfile,
    ConsultantCertification,
    ConsultantExperience,
    ConsultantSecteur,
    ConsultantZoneGeographique,
    Expertise,
    Langue,
    ProfileDataHistory,
    SecteurActivite,
    ZoneGeographique,
    _snapshot_instance,
)
from amee.access import has_area_access


class ProfileCatalogAdmin(admin.ModelAdmin):
    """Référentiels modifiables uniquement par le gestionnaire explicitement habilité."""

    def has_module_permission(self, request):
        return request.user.is_superuser or request.user.has_perm("roster.manage_profile_catalog")

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.has_perm("roster.view_profile_catalog") or request.user.has_perm(
            "roster.manage_profile_catalog"
        )

    def has_add_permission(self, request):
        return request.user.is_superuser or request.user.has_perm("roster.manage_profile_catalog")

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.has_perm("roster.manage_profile_catalog")

    def has_delete_permission(self, request, obj=None):
        # Les codes sont dépréciés par est_actif=False; ils ne sont jamais supprimés.
        return False

    readonly_fields = ("code", "cree_le", "mis_a_jour_le")
    list_display = ("code", "libelle", "version", "est_actif", "ordre", "mis_a_jour_le")
    list_filter = ("est_actif",)
    search_fields = ("code", "libelle", "definition")

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields["motif_catalogue"] = forms.CharField(
            label="Motif de la modification",
            help_text="Expliquez l’ajout, la correction, le changement de définition ou la dépréciation.",
            widget=forms.Textarea(attrs={"rows": 3}),
        )
        return form

    def save_model(self, request, obj, form, change):
        precedent = type(obj).objects.get(pk=obj.pk) if change else None
        etat_avant = _snapshot_instance(precedent) if precedent else {}
        super().save_model(request, obj, form, change)
        ProfileDataHistory.enregistrer(
            obj,
            "MODIFICATION_CATALOGUE" if change else "CREATION_CATALOGUE",
            acteur=request.user,
            motif=form.cleaned_data["motif_catalogue"].strip(),
            etat_avant=etat_avant,
        )


@admin.register(Expertise)
class ExpertiseAdmin(ProfileCatalogAdmin):
    list_display = ("code", "libelle", "parent", "version", "est_actif", "ordre")


@admin.register(SecteurActivite)
class SecteurActiviteAdmin(ProfileCatalogAdmin):
    list_display = ("code", "libelle", "parent", "version", "est_actif", "ordre")


@admin.register(Langue)
class LangueAdmin(ProfileCatalogAdmin):
    pass


@admin.register(ZoneGeographique)
class ZoneGeographiqueAdmin(ProfileCatalogAdmin):
    list_display = ("code", "libelle", "type_zone", "parent", "version", "est_actif", "ordre")
    list_filter = ("type_zone", "est_actif")


@admin.register(CatalogProposal)
class CatalogProposalAdmin(admin.ModelAdmin):
    list_display = ("libelle_propose", "type_terme", "statut", "propose_par", "cree_le", "examine_par", "lien_decision")
    list_filter = ("type_terme", "statut", "cree_le")
    search_fields = ("libelle_propose", "definition_proposee", "justification")
    readonly_fields = tuple(field.name for field in CatalogProposal._meta.fields)

    def has_module_permission(self, request):
        return request.user.is_superuser or request.user.has_perm("roster.review_catalog_proposals")

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or request.user.has_perm("roster.review_catalog_proposals")

    def has_add_permission(self, request):
        # Les propositions viendront du formulaire consultant; l’admin ne crée pas de demande.
        return False

    def has_change_permission(self, request, obj=None):
        # La modification brute reste désactivée; la décision passe par la vue dédiée et le service métier.
        return request.user.is_superuser or request.user.has_perm("roster.review_catalog_proposals")

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                "<path:object_id>/decider/",
                self.admin_site.admin_view(self.decider_view),
                name="roster_catalogproposal_decider",
            ),
        ]
        return custom_urls + urls

    @admin.display(description="Action")
    def lien_decision(self, obj):
        if obj.statut != "A_EXAMINER":
            return "—"
        url = reverse("admin:roster_catalogproposal_decider", args=(obj.pk,))
        return format_html('<a class="button" href="{}">Examiner</a>', url)

    def decider_view(self, request, object_id):
        proposal = get_object_or_404(CatalogProposal, pk=object_id)
        if not (request.user.is_superuser or request.user.has_perm("roster.review_catalog_proposals")):
            return self._forbidden(request)

        modeles = {
            "EXPERTISE": Expertise,
            "SECTEUR": SecteurActivite,
            "LANGUE": Langue,
            "GEOGRAPHIE": ZoneGeographique,
        }
        modele_cible = modeles[proposal.type_terme]

        class DecisionForm(forms.Form):
            statut = forms.ChoiceField(choices=(
                ("ACCEPTEE", "Créer une nouvelle entrée à partir de la proposition"),
                ("FUSIONNEE", "Fusionner avec une entrée existante"),
                ("REFUSEE", "Refuser"),
            ))
            cible = forms.ModelChoiceField(
                queryset=modele_cible.objects.filter(est_actif=True).order_by("libelle"), required=False
            )
            nouveau_code = forms.CharField(
                label="Code stable de la nouvelle entrée", required=False, max_length=40,
                help_text="Requis seulement pour créer une nouvelle entrée.",
            )
            type_zone = forms.ChoiceField(
                label="Type de zone", choices=ZoneGeographique.TYPE_CHOICES, required=False,
            )
            commentaire = forms.CharField(label="Motif de la décision", widget=forms.Textarea(attrs={"rows": 3}))

            def clean(self):
                cleaned = super().clean()
                statut = cleaned.get("statut")
                if statut == "FUSIONNEE" and not cleaned.get("cible"):
                    self.add_error("cible", "Choisissez l’entrée existante correspondante.")
                if statut == "ACCEPTEE" and not cleaned.get("nouveau_code"):
                    self.add_error("nouveau_code", "Indiquez un code stable pour créer cette entrée.")
                if statut == "ACCEPTEE" and proposal.type_terme == "GEOGRAPHIE" and not cleaned.get("type_zone"):
                    self.add_error("type_zone", "Indiquez le type de zone géographique.")
                return cleaned

        form = DecisionForm(request.POST or None)
        form.fields["cible"].label = f"Entrée {proposal.get_type_terme_display()} concernée"
        if request.method == "POST" and form.is_valid():
            statut = form.cleaned_data["statut"]
            cible = form.cleaned_data["cible"]
            try:
                with transaction.atomic():
                    if statut == "ACCEPTEE":
                        champs = {
                            "code": form.cleaned_data["nouveau_code"].strip(),
                            "libelle": proposal.libelle_propose,
                            "definition": proposal.definition_proposee,
                            "synonymes": [],
                            "version": 1,
                            "est_actif": True,
                        }
                        if proposal.type_terme == "GEOGRAPHIE":
                            champs["type_zone"] = form.cleaned_data["type_zone"]
                        cible = modele_cible(**champs)
                        cible.full_clean()
                        cible.save()
                        ProfileDataHistory.enregistrer(
                            cible,
                            "CREATION_CATALOGUE",
                            acteur=request.user,
                            motif=f"Créée après acceptation de la proposition #{proposal.pk}.",
                        )
                    elif statut == "REFUSEE":
                        cible = None
                    proposal.examiner(
                        statut,
                        par=request.user,
                        commentaire=form.cleaned_data["commentaire"],
                        cible=cible,
                    )
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                self.message_user(request, "La proposition a été examinée et historisée.", messages.SUCCESS)
                return HttpResponseRedirect(reverse("admin:roster_catalogproposal_changelist"))

        context = {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "title": f"Examiner : {proposal.libelle_propose}",
            "proposal": proposal,
            "form": form,
        }
        return render(request, "admin/roster/catalogproposal/decide.html", context)

    def _forbidden(self, request):
        from django.core.exceptions import PermissionDenied
        raise PermissionDenied


@admin.register(ProfileDataHistory)
class ProfileDataHistoryAdmin(admin.ModelAdmin):
    list_display = ("evenement", "content_type", "object_id", "acteur", "cree_le")
    list_filter = ("evenement", "content_type", "cree_le")
    search_fields = ("motif",)
    readonly_fields = tuple(field.name for field in ProfileDataHistory._meta.fields)

    def has_module_permission(self, request):
        return (
            request.user.is_superuser
            or request.user.has_perm("roster.view_profile_catalog")
            or request.user.has_perm("roster.manage_profile_catalog")
            or request.user.has_perm("roster.review_catalog_proposals")
            or has_area_access(request.user, "bureau")
        )

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if request.user.is_superuser or has_area_access(request.user, "bureau"):
            return queryset
        modeles_catalogue = ["expertise", "secteuractivite", "langue", "zonegeographique"]
        if request.user.has_perm("roster.review_catalog_proposals"):
            modeles_catalogue.append("catalogproposal")
        if request.user.has_perm("roster.review_consultant_profile_data"):
            modeles_catalogue.extend([
                "consultantexpertise", "consultantlangue", "consultantsecteur", "consultantzonegeographique",
                "consultantcertification", "consultantexperience",
            ])
        return queryset.filter(
            content_type__app_label="roster",
            content_type__model__in=modeles_catalogue,
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ConsultantDeclarationAdmin(admin.ModelAdmin):
    """Déclarations en lecture seule avec décision de revue historisée."""

    actions = None

    def get_urls(self):
        return [path("<path:object_id>/examiner/", self.admin_site.admin_view(self.examiner_view), name=f"roster_{self.model._meta.model_name}_examiner")] + super().get_urls()

    def get_list_display(self, request):
        return (*self.list_display, "lien_revue")

    @admin.display(description="Revue")
    def lien_revue(self, obj):
        if obj.etat_revue == "RETIRE":
            return "Retiré"
        url = reverse(f"admin:roster_{self.model._meta.model_name}_examiner", args=(obj.pk,))
        return format_html('<a class="button" href="{}">Examiner</a>', url)

    def examiner_view(self, request, object_id):
        if not (request.user.is_superuser or request.user.has_perm("roster.review_consultant_profile_data")):
            from django.core.exceptions import PermissionDenied
            raise PermissionDenied
        declaration = get_object_or_404(self.model, pk=object_id)

        class RevueForm(forms.Form):
            etat = forms.ChoiceField(choices=(("VERIFIE", "Vérifier"), ("A_CORRIGER", "Demander une correction")))
            commentaire = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 4}))

            def clean(self):
                cleaned = super().clean()
                if cleaned.get("etat") == "A_CORRIGER" and not cleaned.get("commentaire", "").strip():
                    self.add_error("commentaire", "Un motif est obligatoire pour demander une correction.")
                return cleaned

        form = RevueForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            try:
                declaration.examiner(form.cleaned_data["etat"], request.user, form.cleaned_data["commentaire"])
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                self.message_user(request, "La revue a été enregistrée dans l’historique.", messages.SUCCESS)
                return HttpResponseRedirect(reverse(f"admin:roster_{self.model._meta.model_name}_changelist"))

        context = {
            **self.admin_site.each_context(request), "opts": self.model._meta,
            "title": f"Examiner la déclaration — {declaration}", "declaration": declaration, "form": form,
            "changelist_url": reverse(f"admin:roster_{self.model._meta.model_name}_changelist"),
        }
        return render(request, "admin/roster/declaration/review.html", context)

    def has_module_permission(self, request):
        return request.user.is_superuser or has_area_access(request.user, "bureau") or request.user.has_perm(
            "roster.review_consultant_profile_data"
        )

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser or has_area_access(request.user, "bureau") or request.user.has_perm(
            "roster.review_consultant_profile_data"
        )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ConsultantExpertise)
class ConsultantExpertiseAdmin(ConsultantDeclarationAdmin):
    list_display = ("profil", "expertise", "niveau_declare", "annees_experience", "etat_revue", "origine")
    list_filter = ("etat_revue", "origine", "expertise")
    search_fields = ("profil__user__email", "expertise__code", "expertise__libelle")


@admin.register(ConsultantSecteur)
class ConsultantSecteurAdmin(ConsultantDeclarationAdmin):
    list_display = ("profil", "secteur", "etat_revue", "origine")
    list_filter = ("etat_revue", "origine", "secteur")
    search_fields = ("profil__user__email", "secteur__code", "secteur__libelle")


@admin.register(ConsultantLangue)
class ConsultantLangueAdmin(ConsultantDeclarationAdmin):
    list_display = ("profil", "langue", "niveau_declare", "etat_revue", "origine")
    list_filter = ("etat_revue", "origine", "langue", "niveau_declare")
    search_fields = ("profil__user__email", "langue__code", "langue__libelle")


@admin.register(ConsultantZoneGeographique)
class ConsultantZoneGeographiqueAdmin(ConsultantDeclarationAdmin):
    list_display = ("profil", "zone", "etat_revue", "origine")
    list_filter = ("etat_revue", "origine", "zone__type_zone")
    search_fields = ("profil__user__email", "zone__code", "zone__libelle")


@admin.register(ConsultantCertification)
class ConsultantCertificationAdmin(ConsultantDeclarationAdmin):
    list_display = ("profil", "intitule", "organisme", "date_expiration", "etat_revue", "partage_client")
    list_filter = ("etat_revue", "partage_client")
    search_fields = ("profil__user__email", "intitule", "organisme", "domaine")
    readonly_fields = tuple(field.name for field in ConsultantCertification._meta.fields)


@admin.register(ConsultantExperience)
class ConsultantExperienceAdmin(ConsultantDeclarationAdmin):
    list_display = ("profil", "titre_role", "date_debut", "date_fin", "etat_revue", "partage_client")
    list_filter = ("etat_revue", "partage_client")
    search_fields = ("profil__user__email", "titre_role", "resume_partageable")
    readonly_fields = tuple(field.name for field in ConsultantExperience._meta.fields)

@admin.register(ConsultantProfile)
class ConsultantProfileAdmin(admin.ModelAdmin):

    def has_module_permission(self, request):
        return has_area_access(request.user, "bureau") and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return has_area_access(request.user, "bureau") and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return has_area_access(request.user, "bureau") and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return has_area_access(request.user, "bureau") and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return has_area_access(request.user, "bureau") and super().has_delete_permission(request, obj)

    list_display = (
        "id",
        "get_user_id",
        "user",
        "statut",
 
  
        "est_disponible",
        "date_validation",
    )

    list_filter = (
        "statut",
 
        "est_disponible",
    )
    search_fields = ("user__email", "user__id_membre_association")
    readonly_fields = ("statut",)
    actions = ["valider_candidature", "rejeter_candidature"]

    # -----------------------------
    # Affichage User ID
    # -----------------------------
    @admin.display(description="User ID")
    def get_user_id(self, obj):
        return obj.user.id

    @admin.action(description="Valider la candidature (BUREAU)")
    def valider_candidature(self, request, queryset):
        for profil in queryset:
            if profil.statut == "SOUMIS":
                try:
                    profil.valider(validateur=request.user)
                except ValidationError as erreur:
                    self.message_user(request, f"{profil.user.email}: {' '.join(erreur.messages)}", messages.ERROR)

    @admin.action(description="Rejeter la candidature")
    def rejeter_candidature(self, request, queryset):
        for profil in queryset:
            if profil.statut == "SOUMIS":
                profil.refuser(validateur=request.user)
