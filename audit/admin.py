from django.contrib import admin

from audit.models import AuditEvent


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    list_display = ("cree_le", "domaine", "action", "objet_type", "objet_id", "acteur")
    list_filter = ("domaine", "action", "cree_le")
    search_fields = ("objet_type", "objet_id", "motif")
    readonly_fields = tuple(field.name for field in AuditEvent._meta.fields)
    date_hierarchy = "cree_le"

    def has_module_permission(self, request):
        return request.user.is_superuser or getattr(request.user, "role", None) == "SUPERADMIN"  # AnonymousUser: pas de rôle

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
