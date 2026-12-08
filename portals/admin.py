from django.contrib import admin
from django.db import transaction
from portals.models import PourvoyeurProfile, SecteurActivitePourvoyeur
from django.utils.html import format_html
from amee.access import has_area_access


@admin.register(SecteurActivitePourvoyeur)
class SecteurActivitePourvoyeurAdmin(admin.ModelAdmin):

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

    list_display = ("libelle", "ordre", "est_actif")
    list_editable = ("ordre", "est_actif")
    search_fields = ("libelle",)
    ordering = ("ordre", "libelle")


@admin.register(PourvoyeurProfile)
class PourvoyeurProfileAdmin(admin.ModelAdmin):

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

    # -----------------------------
    # LISTE PRINCIPALE
    # -----------------------------
    list_display = (
        "logo_preview",
        "nom_entreprise",
        "email_pro",
        "nom_contact",
        "statut_onboarding",
        "est_verifie",
        "user_active",
        "cree_le",
    )

    list_filter = (
        "statut_onboarding",
        "est_verifie",
        "cree_le",
    )

    search_fields = (
        "nom_entreprise",
        "email_pro",
        "nom_contact",
    )

    ordering = ("-cree_le",)

    actions = ["valider_pourvoyeurs"]

    # -----------------------------
    # ORGANISATION FORMULAIRE
    # -----------------------------
    fieldsets = (

        ("Compte utilisateur", {
            "fields": ("user", "valide_par")
        }),

        ("Onboarding", {
            "fields": (
                "statut_onboarding",
                "est_verifie",
            )
        }),

        ("Entreprise", {
            "fields": (
                "nom_entreprise",
                "secteur_activite_catalogue",
                "secteur_activite_autre",
                "secteur_activite",
                "logo",
            )
        }),

        ("Contact", {
            "fields": (
                "nom_contact",
                "fonction_contact",
                "email_pro",
                "telephone_pro",
            )
        }),

        ("Audit", {
            "fields": ("cree_le",)
        }),
    )

    # -----------------------------
    # COLONNE ETAT USER
    # -----------------------------
    @admin.display(boolean=True, description="Compte actif")
    def user_active(self, obj):
        return obj.user.is_active
    
    
    @admin.display(description="Logo")
    def logo_preview(self, obj):
        if obj.logo:
            return format_html(
                '<img src="{}" style="height:40px;border-radius:6px;" />',
                obj.logo.url
            )
        return "-"

    @admin.action(description="Valider les pourvoyeurs d'emploi sélectionnés")
    def valider_pourvoyeurs(self, request, queryset):
        for pourvoyeur in queryset:
            with transaction.atomic():
                pourvoyeur.est_verifie = True
                from workflow.transitions import transition_status
                transition_status(
                    pourvoyeur,
                    "VALIDE",
                    actor=request.user,
                    reason="Pourvoyeur validé par le Bureau",
                    field_name="statut_onboarding",
                )
                pourvoyeur.user.is_active = True
                pourvoyeur.user.save()
                pourvoyeur.save()

    readonly_fields = ("statut_onboarding", "cree_le")  # le statut ne change que par l'action « valider »
