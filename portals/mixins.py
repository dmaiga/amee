from django.shortcuts import redirect
from django.contrib.auth import logout
from django.contrib import messages

from portals.decorators import redirection_hors_espace


class PortalAccessMixin:

    access_level = None  # "pourvoyeur" | "espace" | "member" | "consultant"

    def dispatch(self, request, *args, **kwargs):

        user = request.user

        # -------------------
        # NON CONNECTÉ
        # -------------------
        if not user.is_authenticated:
            return redirect("login")

        # -------------------
        # COMPTE BLOQUÉ
        # -------------------
        if not user.is_active or not user.is_active_account:
            logout(request)
            return redirect("login")

        retour = redirection_hors_espace(user, self.access_level)
        if retour is not None:
            return retour

        # -------------------
        # POURVOYEUR
        # -------------------
        if self.access_level == "pourvoyeur":
            if user.role != "POURVOYEUR":
                logout(request)
                return redirect("login")

        # -------------------
        # MEMBER
        # -------------------
        if self.access_level in ["member", "consultant"]:

            adhesion = getattr(user, "membership", None)

            if not adhesion or not adhesion.est_membre_actif:
                messages.error(
                    request,
                    "Votre adhésion n'est pas active."
                )
                return redirect("portal_dashboard")

        # -------------------
        # CONSULTANT
        # -------------------
        if self.access_level == "consultant":

            profil = getattr(user, "profil_roster", None)

            if not profil or not profil.est_actif_roster:
                messages.error(
                    request,
                    "Accès réservé aux consultants validés."
                )
                return redirect("portal_dashboard")

        return super().dispatch(request, *args, **kwargs)
    
