from django.contrib import admin, messages

from accounts.models import User
from amee.mailing import salutation, send_password_setup_email


def desactiver_utilisateurs(modeladmin, request, queryset):
    queryset.update(is_active=False)

desactiver_utilisateurs.short_description = "Désactiver les comptes"


def reset_password(modeladmin, request, queryset):
    """Envoie à chaque utilisateur un lien pour choisir son mot de passe (aucun mot de passe n'est défini ici)."""

    for user in queryset:
        envoye = send_password_setup_email(
            user,
            subject="Réinitialisation de votre mot de passe - AMEE",
            intro=f"{salutation(user.first_name)}\n\nL'équipe d'administration de l'AMEE a demandé la réinitialisation de votre mot de passe.",
        )
        if envoye:
            messages.success(request, f"{user.email} → lien de réinitialisation envoyé.")
        else:
            messages.error(request, f"{user.email} → l'email n'a pas pu être envoyé (voir les journaux).")

reset_password.short_description = "Envoyer un lien de réinitialisation du mot de passe"


@admin.register(User)
class UserAdmin(admin.ModelAdmin):

    list_display = ('id','username','email','is_staff','is_active')
    list_filter = ('is_staff','is_active')
    search_fields = ('email','username')
    readonly_fields = ('id_membre_association',)

    actions = [reset_password, desactiver_utilisateurs]
