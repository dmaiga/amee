from django.contrib import admin

from web_public.models import ParametresAssociation


@admin.register(ParametresAssociation)
class ParametresAssociationAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not ParametresAssociation.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False
