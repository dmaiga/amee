from django.contrib import admin
from quality_control.models import Feedback, IncidentReview, JournalIncident, Sanction, Signalement
from django.utils.html import format_html
from amee.access import has_area_access


class BureauAdminMixin:
    """Restreint les dossiers qualité aux rôles autorisés dans l'espace Bureau."""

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



# =====================================================
# Action Admin
# =====================================================
@admin.action(description="Appliquer une sanction de niveau 1 (surveillance)")
def sanction_niveau_1(modeladmin, request, queryset):
    for incident in queryset:
        if incident.statut != "CLOTURE":
            incident.creer_sanction(
                niveau=1,
                commentaire="Sanction suite enquête AMEE",
                acteur=request.user,
            )


@admin.action(description="Appliquer une sanction de niveau 2 (suspension de 1 mois)")
def sanction_niveau_2(modeladmin, request, queryset):
    for incident in queryset:
        incident.creer_sanction(
            niveau=2,
            commentaire="Suspension décidée par AMEE",
            duree_mois=1,
            acteur=request.user,
        )

@admin.action(description="Passer en analyse")
def passer_en_analyse(modeladmin, request, queryset):
    from workflow.transitions import transition_status
    for incident in queryset:
        transition_status(incident, "ANALYSE", actor=request.user, reason="Analyse demandée")
        incident.journaliser(request.user, "ANALYSE")


# =====================================================
# Feedback Admin
# =====================================================

@admin.register(Feedback)
class FeedbackAdmin(BureauAdminMixin, admin.ModelAdmin):

    list_display = (
        "id",
        "contact_request",
        "pourvoyeur",
        "get_consultant",
        "note",
        "cree_le",
    )

    list_filter = (
        "note",
        "cree_le",
    )

    search_fields = (
        "pourvoyeur__email",
        "contact_request__consultant__email",
        "contact_request__mission__titre",
    )

    readonly_fields = (
        "cree_le",
    )

    ordering = ("-cree_le",)

    def get_consultant(self, obj):
        return obj.contact_request.consultant
    get_consultant.short_description = "Consultant"


# =====================================================
# Sanction Admin
# =====================================================

@admin.register(Sanction)
class SanctionAdmin(BureauAdminMixin, admin.ModelAdmin):

    list_display = (
        "id",
        "cible",
        "get_mission",
        "niveau",
        "cree_le",
    )

    list_filter = (
        "niveau",
        "cree_le",
    )

    search_fields = (
        "cible__email",
        "incident__contact_request__mission__titre",
    )

    readonly_fields = ("cree_le",)

    ordering = ("-cree_le",)

    def get_mission(self, obj):
        return obj.incident.contact_request.mission.titre

    get_mission.short_description = "Mission"


# =====================================================
# Signalement Admin (lecture seule)
# =====================================================

@admin.register(Signalement)
class SignalementAdmin(BureauAdminMixin, admin.ModelAdmin):

    list_display = ("id", "contact_request", "auteur", "cible", "categorie", "cree_le")
    list_filter = ("categorie", "cree_le")
    search_fields = ("auteur__email", "cible__email", "contact_request__mission__titre")
    readonly_fields = ("contact_request", "auteur", "cible", "categorie", "description", "cree_le")
    ordering = ("-cree_le",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class JournalIncidentInline(admin.TabularInline):
    model = JournalIncident
    extra = 0
    readonly_fields = ("acteur", "action", "detail", "cree_le")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


# =====================================================
# IncidentReview Admin
# =====================================================

@admin.register(IncidentReview)
class IncidentReviewAdmin(BureauAdminMixin, admin.ModelAdmin):

    list_display = (
        "id",
        "get_mission",
        "cible",
        "statut_cible",
        "statut",
        "cree_le",
    )

    list_filter = (
        "statut",
        "cree_le",
    )

    search_fields = (
        "cible__email",
        "contact_request__mission__titre",
        "contact_request__pourvoyeur__email",
    )

    readonly_fields = ("statut", "date_cloture")
    inlines = [JournalIncidentInline]
    actions = [
        passer_en_analyse,
        sanction_niveau_1,
        sanction_niveau_2,
    ]

    ordering = ("-cree_le",)

    def get_mission(self, obj):
        return obj.contact_request.mission.titre

    get_mission.short_description = "Mission"

    def statut_cible(self, obj):
        statut = obj.cible.statut_qualite

        colors = {
            "NORMAL": "green",
            "SURVEILLANCE": "orange",
            "SUSPENDU": "red",
            "BANNI": "darkred",
        }

        return format_html(
            '<b style="color:{};">{}</b>',
            colors.get(statut, "black"),
            statut
        )
