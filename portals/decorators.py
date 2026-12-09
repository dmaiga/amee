from django.shortcuts import redirect
from django.contrib.auth import logout
from django.contrib import messages

def redirection_hors_espace(user, level):
    """Où renvoyer, sans message d'erreur, une personne qui frappe à la mauvaise porte de l'espace.

    - Niveau « espace » : lecture et profil, ouverts à toute personne de l'espace (membre, candidat à
      l'adhésion). Un pourvoyeur a son propre espace.
    - Niveau « contenus » : articles et ressources non réservées, ouverts à tout compte connecté et actif, y
      compris le pourvoyeur, dans le gabarit de son propre espace.
    - Niveaux « member » et « consultant » : un candidat à l'adhésion (VISITEUR) est ramené à son dossier,
      où il peut lire les articles et les ressources en attendant la validation.
    Renvoie None quand la vérification normale doit se poursuivre.
    """
    if level == "espace" and user.role == "POURVOYEUR":
        return redirect("pourvoyeur-dashboard")
    if level in ("member", "consultant") and user.role == "VISITEUR":
        return redirect("adhesion_dossier")
    return None


def portal_access_required(level):

    def decorator(view_func):

        def wrapper(request, *args, **kwargs):

            user = request.user

            # NON CONNECTÉ
            if not user.is_authenticated:
                return redirect("login")

            # COMPTE BLOQUÉ
            if not user.is_active or not user.is_active_account:
                logout(request)
                return redirect("login")

            retour = redirection_hors_espace(user, level)
            if retour is not None:
                return retour

            # MEMBER / CONSULTANT CHECK
            if level in ["member", "consultant"]:

                membership = getattr(user, "membership", None)

                if not membership:
                    messages.error(
                        request,
                        "Aucune adhésion trouvée."
                    )
                    return redirect("login")

                if not membership.est_membre_actif:
                    messages.error(
                        request,
                        "Votre adhésion n'est pas validée ou sa date d'expiration est dépassée."
                    )
                    return redirect("login")



            # CONSULTANT CHECK : profil consultant validé (la disponibilité n'est pas exigée, pour que
            # le consultant indisponible retrouve ses invitations, missions et mises en relation)
            if level == "consultant":
                profil = getattr(user, "profil_roster", None)

                if not profil or profil.statut != "VALIDE":
                    messages.error(request, "Accès réservé aux consultants validés.")
                    return redirect("portal_dashboard")

            # POURVOYEUR CHECK
            if level == "pourvoyeur":
                if user.role != "POURVOYEUR":
                    logout(request)
                    return redirect("login")

            return view_func(request, *args, **kwargs)

        return wrapper

    return decorator


from functools import wraps


def bureau_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        user = request.user
        

        # Non connecté
        if not user.is_authenticated:
            return redirect("login")

        if user.is_superuser:
            return view_func(request, *args, **kwargs)
        
        # Compte bloqué
        if not user.is_active_account:
            return redirect("login")

        # Vérification bureau actif
        if not user.est_membre_bureau_actif:
            messages.error(
                request,
                "Accès réservé au bureau exécutif."
            )
            return redirect("portal_dashboard")

        return view_func(request, *args, **kwargs)

    return wrapper
