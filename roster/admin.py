from django.contrib import messages
from django.core.exceptions import ValidationError
from django.contrib import admin
from roster.models import ConsultantProfile
from amee.access import has_area_access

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
