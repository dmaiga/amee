from django.contrib import admin
from django.utils.html import format_html
from .models import PaymentOperation, Transaction
from .services import appliquer_transaction, valider_transaction
from amee.access import has_area_access


@admin.register(PaymentOperation)
class PaymentOperationAdmin(admin.ModelAdmin):
    list_display = ("id", "statut", "membre", "organization", "acteur", "mode_paiement", "cree_le")
    list_filter = ("statut", "mode_paiement", "cree_le")
    search_fields = ("cle_idempotence", "reference_externe", "membre__email", "description")
    readonly_fields = tuple(field.name for field in PaymentOperation._meta.fields)

    def has_module_permission(self, request):
        return has_area_access(request.user, "tresorerie") and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return has_area_access(request.user, "tresorerie") and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):

    def has_module_permission(self, request):
        return has_area_access(request.user, "tresorerie") and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return has_area_access(request.user, "tresorerie") and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        # Toute nouvelle écriture doit passer par le service qui crée son opération idempotente.
        return False

    def has_change_permission(self, request, obj=None):
        return has_area_access(request.user, "tresorerie") and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return False

    # ===============================
    # LIST DISPLAY
    # ===============================
    list_display = (
        "id",
        "affichage_payeur",
        "categorie",
        "type_transaction",
        "montant",
        "statut_badge",
        "date_transaction",
        "operation",
        "cree_par",
    )

    list_filter = (
        "statut",
        "categorie",
        "type_transaction",
        "date_transaction",
    )

    search_fields = (
        "membre__email",
        "email_payeur",
        "description",
    )

    ordering = ("-cree_le",)

    # ===============================
    # AFFICHAGE PAYEUR INTELLIGENT
    # ===============================
    def affichage_payeur(self, obj):
        if obj.membre:
            return f"{obj.membre.email} ({obj.membre.id_membre_association})"
        return obj.email_payeur or "-"
    affichage_payeur.short_description = "Payeur"

    # ===============================
    # BADGE STATUT
    # ===============================
    def statut_badge(self, obj):

        colors = {
            "BROUILLON": "orange",
            "VALIDEE": "green",
            "ANNULEE": "red",
        }

        return format_html(
            '<b style="color:{};">{}</b>',
            colors.get(obj.statut, "black"),
            obj.get_statut_display()
        )

    statut_badge.short_description = "Statut"

    # ===============================
    # ACTIONS COMPTABLES
    # ===============================
    @admin.action(description="✅ Valider les transactions")
    def valider_transactions(self, request, queryset):
        for transaction in queryset.filter(statut="BROUILLON"):
            valider_transaction(transaction, par=request.user)

    @admin.action(description="❌ Annuler les transactions (brouillons seulement)")
    def annuler_transactions(self, request, queryset):
        # Une transaction validée ne s’annule pas depuis l’admin; une suppression traçable passe par le backoffice.
        from workflow.transitions import transition_status
        for transaction in queryset.filter(statut="BROUILLON"):
            transition_status(transaction, "ANNULEE", actor=request.user, reason="Annulation comptable")

    actions = [
        "valider_transactions",
        "annuler_transactions",
    ]

    # ===============================
    # LOCK APRÈS VALIDATION
    # ===============================
    def get_readonly_fields(self, request, obj=None):

        if obj and obj.statut == "VALIDEE":
            return tuple(field.name for field in Transaction._meta.fields)

        # Le statut passe uniquement par les actions de validation/annulation.
        return (
            "statut", "cree_par", "cree_le", "appliquee_le", "transaction_reference",
            "operation", "numero_ligne_operation",
        )

    # ===============================
    # AUTO CREATEUR
    # ===============================
    def save_model(self, request, obj, form, change):
        if not obj.cree_par:
            obj.cree_par = request.user
        super().save_model(request, obj, form, change)
        # Une transaction enregistrée directement comme « validée » doit avoir ses effets.
        if obj.statut == "VALIDEE":
            appliquer_transaction(obj)
