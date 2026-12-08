from django.contrib import admin

from amee.access import has_area_access
from tickets.models import Ticket, TicketMessage


class TicketMessageInline(admin.TabularInline):
    model = TicketMessage
    extra = 0
    readonly_fields = ("auteur", "texte", "cree_le")
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("id", "sujet", "categorie", "statut", "utilisateur", "assigne_a", "interne", "mis_a_jour_le")
    list_filter = ("statut", "categorie", "interne")
    search_fields = ("sujet", "utilisateur__email")
    readonly_fields = ("statut", "cree_le", "mis_a_jour_le")
    inlines = [TicketMessageInline]

    def has_module_permission(self, request):
        return has_area_access(request.user, "bureau") and super().has_module_permission(request)
