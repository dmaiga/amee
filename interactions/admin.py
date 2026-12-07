from django.contrib import admin
from interactions.models import ContactRequest


@admin.register(ContactRequest)
class ContactRequestAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "mission",
        "pourvoyeur",
        "consultant",
        "statut",
        "date_suivi_prevu",
        "suivi_effectue",
        "cree_le",
    )

    list_filter = (
        "statut",
        "suivi_effectue",
        "cree_le",
    )

    search_fields = (
        "pourvoyeur__email",
        "consultant__email",
        "mission__titre",
    )

    readonly_fields = (
        "cree_le",
        "statut",
    )

    ordering = ("-cree_le",)

from django.utils import timezone


@admin.action(description="Marquer le suivi comme effectué")
def marquer_suivi(modeladmin, request, queryset):
    queryset.update(
        suivi_effectue=True,
        date_suivi_reel=timezone.now()
    )
