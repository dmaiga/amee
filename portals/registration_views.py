"""Vues d'inscription, de confirmation de compte et de connexion."""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme

from accounts.models import User
from amee import antiabus, inscription
from amee.access import has_area_access
from amee.mailing import absolute_url, login_url
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from portals.forms import (
    AdhesionDossierForm,
    CandidatRegistrationForm,
    PourvoyeurRegistrationForm,
    CustomSetPasswordForm,
)
from portals.models import PourvoyeurProfile


def _message_inscription(request, tag, envoye, efface_brouillon=True):
    """Message d'après inscription. Identique pour une inscription saine et une inscription écartée."""
    tags = tag if efface_brouillon else ""
    if envoye:
        messages.success(
            request,
            "Inscription enregistrée. Consultez votre email pour confirmer votre adresse et choisir votre mot de passe.",
            extra_tags=tags,
        )
    else:
        messages.warning(
            request,
            "Votre inscription est enregistrée, mais l'email de confirmation n'a pas pu être envoyé. "
            "Utilisez « Je n'ai pas reçu mon email » ou contactez l'AMEE.",
            extra_tags=tags,
        )


def _notifier_compte_existant(email):
    """Adresse déjà inscrite: on ne le dit pas au visiteur, on prévient le titulaire par email."""
    from django.urls import reverse
    message = (
        "Bonjour,\n\n"
        "Une inscription vient d'être demandée avec cette adresse, mais elle possède déjà un compte AMEE.\n\n"
        f"Pour vous connecter : {login_url()}\n"
        f"Mot de passe oublié : {absolute_url(reverse('password_reset'))}\n\n"
        "Si vous n'êtes pas à l'origine de cette demande, ignorez simplement cet email.\n\n"
        "L'équipe AMEE"
    )
    envoyer(TypeCourrier.COMPTE_EXISTANT, email, "Un compte existe déjà pour cette adresse - AMEE", message)


def register_view(request):
    """Inscription publique: pourvoyeur d'emploi ou candidat à l'adhésion.

    Même règle pour les deux: contrôle anti-abus, puis email de confirmation envoyé
    seulement aux inscriptions saines. Le compte reste inactif jusqu'à la confirmation.
    Le candidat ne donne ici que ses informations de contact; ses pièces viennent ensuite.
    """

    user_type = request.GET.get("type")
    if user_type == "client":  # ancien paramètre des liens déjà diffusés
        user_type = "pourvoyeur"

    pourvoyeur_form = PourvoyeurRegistrationForm()
    member_form = CandidatRegistrationForm()

    if request.method == "POST":

        user_type = request.POST.get("user_type")

        # ================= POURVOYEUR D'EMPLOI =================
        if user_type == "pourvoyeur":

            pourvoyeur_form = PourvoyeurRegistrationForm(request.POST)

            if pourvoyeur_form.is_valid():

                data = pourvoyeur_form.cleaned_data
                email = data["email_pro"].lower()

                raison = antiabus.controler_formulaire(request, "inscription", email)
                if raison:
                    # Réponse identique à une inscription normale, sans compte ni email.
                    antiabus.journaliser_blocage(request, "inscription", raison)
                    _message_inscription(request, "pourvoyeur-registration", True, efface_brouillon=False)
                    return redirect("login")

                if User.objects.filter(email=email).exists():
                    antiabus.enregistrer_soumission(request, "inscription", email)
                    _notifier_compte_existant(email)
                    _message_inscription(request, "pourvoyeur-registration", True)
                    return redirect("login")

                else:
                    antiabus.enregistrer_soumission(request, "inscription", email)

                    user = inscription.creer_compte_inactif(
                        email=email, role="POURVOYEUR", first_name=data["nom_contact"],
                    )
                    PourvoyeurProfile.objects.create(
                        user=user,
                        est_verifie=False,
                        statut_onboarding="EMAIL_A_CONFIRMER",
                        **data
                    )

                    envoye = inscription.envoyer_confirmation(user)
                    _message_inscription(request, "pourvoyeur-registration", envoye)
                    return redirect("login")

        # ================= CANDIDAT A L'ADHESION =================
        elif user_type == "member":

            member_form = CandidatRegistrationForm(request.POST)

            if member_form.is_valid():

                data = member_form.cleaned_data
                email = data["email"]

                raison = antiabus.controler_formulaire(request, "inscription", email)
                if raison:
                    antiabus.journaliser_blocage(request, "inscription", raison)
                    _message_inscription(request, "member-registration", True, efface_brouillon=False)
                    return redirect("login")

                if User.objects.filter(email=email).exists():
                    antiabus.enregistrer_soumission(request, "inscription", email)
                    _notifier_compte_existant(email)
                    _message_inscription(request, "member-registration", True)
                    return redirect("login")
                else:
                    antiabus.enregistrer_soumission(request, "inscription", email)

                    user = inscription.creer_compte_inactif(
                        email=email, role="VISITEUR",
                        first_name=data["first_name"], last_name=data["last_name"],
                        phone=data["phone"], pays_residence=data["pays_residence"],
                        donnees_acceptees=data["accepte_donnees"],
                        reseau_accepte=data["accepte_reseau"],
                    )

                    envoye = inscription.envoyer_confirmation(user)
                    _message_inscription(request, "member-registration", envoye)
                    return redirect("login")

    return render(request, "auth/register.html", {
        "pourvoyeur_form": pourvoyeur_form,
        "member_form": member_form,
        "user_type": user_type,
        "antiabus_jeton": antiabus.jeton_formulaire(),
        "antiabus_piege": antiabus.PIEGE,
    })


def confirmer_inscription(request, token):
    """Le lien de l'email: confirme l'adresse et fait choisir le mot de passe, en une seule action."""

    user = inscription.lire_jeton(token)

    if user is None:
        return render(request, "auth/confirmation_invalide.html", status=400)

    if user.email_confirme_le and user.is_active:
        messages.info(request, "Votre adresse est déjà confirmée. Connectez-vous.")
        return redirect("login")

    form = CustomSetPasswordForm(user, request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        inscription.activer_compte(user)
        login(request, user)
        messages.success(request, "Adresse confirmée. Bienvenue à l'AMEE.")
        return redirect_user_by_role(user)

    return render(request, "auth/confirmer_inscription.html", {"form": form, "compte": user})


def renvoyer_confirmation(request):
    """Renvoie le lien de confirmation. La réponse est toujours la même, que le compte existe ou non."""

    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()

        raison = antiabus.controler_formulaire(request, "renvoi", email)
        if raison:
            antiabus.journaliser_blocage(request, "renvoi", raison)
        else:
            antiabus.enregistrer_soumission(request, "renvoi", email)
            user = User.objects.filter(email=email, email_confirme_le__isnull=True).first()
            if user:
                inscription.envoyer_confirmation(user)

        messages.success(
            request,
            "Si une inscription en attente de confirmation existe pour cette adresse, un nouvel email vient d'être envoyé.",
        )
        return redirect("login")

    return render(request, "auth/renvoyer_confirmation.html", {
        "antiabus_jeton": antiabus.jeton_formulaire(),
        "antiabus_piege": antiabus.PIEGE,
    })


# ==========================================
# Espace du candidat à l'adhésion (étape 2)
# ==========================================

@login_required
def adhesion_dossier(request):
    """Espace limité du candidat: éligibilité et pièces justificatives, puis suivi de l'examen."""

    user = request.user

    if user.role != "VISITEUR":
        return redirect_user_by_role(user)

    membership = getattr(user, "membership", None)

    if membership is None:
        form = AdhesionDossierForm(request.POST or None, request.FILES or None)

        if request.method == "POST" and form.is_valid():
            dossier = form.save(commit=False)
            dossier.user = user
            dossier.save()
            messages.success(
                request,
                "Votre dossier a été transmis. Le Bureau l'examine; vous serez informé de la suite.",
                extra_tags="adhesion-dossier",
            )
            return redirect("adhesion_dossier")

        return render(request, "candidat/dossier.html", {"form": form, "etape": "DOSSIER_A_COMPLETER"})

    return render(request, "candidat/dossier.html", {"membership": membership, "etape": user.etape_inscription})


def plateforme_login(request):
    suite = request.POST.get("next") or request.GET.get("next") or ""
    suite_sure = suite if url_has_allowed_host_and_scheme(
        suite, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ) else ""

    if request.user.is_authenticated:
        # Évite que quelqu'un déjà connecté ne repasse par le login
        if suite_sure:
            return redirect(suite_sure)
        cible = redirect_user_by_role(request.user)
        if cible.url != reverse("login"):
            return cible
        # Aucun espace pour ce compte (par exemple accès de gestion retiré) : se déconnecter au lieu de tourner en rond.
        logout(request)
        return render(request, "auth/login.html", {
            "error": "Ce compte n'a plus d'espace à ouvrir. Contactez l'association si vous pensez qu'il s'agit d'une erreur.",
        })

    if request.method == "POST":
        email = (request.POST.get("email") or "").strip().lower()
        password = request.POST.get("password")

        if antiabus.connexion_bloquee(request, email):
            return render(
                request,
                "auth/login.html",
                {"error": "Trop de tentatives. Patientez quelques minutes avant de réessayer", "email": email, "next": suite_sure},
                status=429,
            )

        user = authenticate(request, email=email, password=password)

        if user:
            login(request, user)
            return redirect(suite_sure) if suite_sure else redirect_user_by_role(user)

        antiabus.noter_echec_connexion(request, email)
        return render(
            request,
            "auth/login.html",
            {"error": "Identifiants invalides", "email": email, "next": suite_sure}
        )

    return render(request, "auth/login.html", {"next": suite_sure})

def redirect_user_by_role(user):
    """
    Fonction utilitaire pour centraliser la logique de redirection
    """
    # Un membre-consultant qui siège aussi au Bureau arrive d'abord sur
    # son espace de travail administratif. Il garde un raccourci vers son portail.
    if has_area_access(user, "tableau_de_bord"):
        return redirect("bo_dashboard")

    # 1. Le pourvoyeur va sur son interface dédiée
    if user.role == "POURVOYEUR":
        return redirect("pourvoyeur-dashboard")

    # 2. Les Membres et Consultants vont sur le portail unique /espace/

    if user.role in ["CONSULTANT", "MEMBER"]:
        return redirect("portal_dashboard")

    # Une personne du groupe de gestion (ancien rôle BUREAU, COMPTA ou SUPERADMIN) dont l'accès à la gestion
    # est retiré garde son espace personnel, tant que son adhésion est active.
    adhesion = getattr(user, "membership", None)
    if adhesion is not None and adhesion.est_membre_actif:
        return redirect("portal_dashboard")

    # 2 bis. Le candidat à l'adhésion va dans son espace limité
    if user.role == "VISITEUR":
        return redirect("adhesion_dossier")

    # Fallback par défaut
    return redirect("login")

def plateforme_logout(request):
    logout(request)
    return redirect("login")
