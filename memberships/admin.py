from django.contrib import admin

from memberships.models import Membership, MembershipPeriod
from amee.access import has_area_access
 
@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        
        'est_actif',
        'date_activation',
        'date_expiration',
    )

    readonly_fields = (
        'user',
        'date_activation',
        'date_expiration',
        'valide_par',
        'cree_le',
        'statut',
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MembershipPeriod)
class MembershipPeriodAdmin(admin.ModelAdmin):
    list_display = ("membership", "date_debut", "date_fin", "statut", "origine", "source_transaction")
    list_filter = ("statut", "origine")
    search_fields = ("membership__user__email", "source_transaction__id")
    readonly_fields = tuple(field.name for field in MembershipPeriod._meta.fields)

    def has_module_permission(self, request):
        return has_area_access(request.user, "tresorerie")

    def has_view_permission(self, request, obj=None):
        return has_area_access(request.user, "tresorerie")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
