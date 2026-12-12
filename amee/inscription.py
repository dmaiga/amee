"""Confirmation d'inscription: lien à usage unique qui valide l'email et fait choisir le mot de passe."""
from django.db import transaction
from django.core import signing
from django.urls import reverse
from django.utils import timezone

from amee.mailing import absolute_url, salutation, set_unknown_password
from amee.courrier import envoyer
from courrier.models import TypeCourrier

SALT = "amee.inscription.confirmation"
VALIDITE = 7 * 24 * 3600


def jeton_confirmation(user):
    return signing.dumps({"u": user.pk, "e": user.email}, salt=SALT)


def lire_jeton(jeton):
    """Utilisateur désigné par un lien valide, ou None (invalide, expiré, email modifié)."""
    from accounts.models import User

    try:
        donnees = signing.loads(jeton, salt=SALT, max_age=VALIDITE)
    except signing.BadSignature:
        return None
    return User.objects.filter(pk=donnees.get("u"), email=donnees.get("e")).first()


def lien_confirmation(user):
    return absolute_url(reverse("confirmer_inscription", args=[jeton_confirmation(user)]))


def creer_compte_inactif(*, email, role, first_name="", last_name="", phone="", pays_residence="", donnees_acceptees=False, reseau_accepte=False):
    """Compte créé sans mot de passe utilisable, inactif jusqu'à la confirmation de l'email."""
    from accounts.models import User

    user = User(
        email=email.lower(), role=role, first_name=first_name, last_name=last_name,
        phone=phone or "", pays_residence=pays_residence or "", is_active=False,
        donnees_acceptees_le=timezone.now() if donnees_acceptees else None,
    )
    set_unknown_password(user)
    if reseau_accepte:
        user.consentement_reseau_le = timezone.now()
    user.save()
    if donnees_acceptees or reseau_accepte:
        from accounts.models import Consentement
        from accounts.visibilite import VERSION_REGLE_RESEAU
        if donnees_acceptees:
            Consentement.objects.create(user=user, type=Consentement.DONNEES, accepte_le=user.donnees_acceptees_le)
        if reseau_accepte:
            Consentement.objects.create(user=user, type=Consentement.RESEAU, version=VERSION_REGLE_RESEAU,
                                        accepte_le=user.consentement_reseau_le)
    return user


def envoyer_confirmation(user):
    """Envoie le lien de confirmation. Renvoie True si l'email est parti."""
    jours = VALIDITE // 86400
    if user.role == "POURVOYEUR":
        intro = "Votre demande d'espace pourvoyeur d'emploi a bien été reçue."
        suite = "Votre accès à la plateforme s'ouvre dès que vous aurez confirmé votre adresse et choisi votre mot de passe."
    else:
        intro = "Votre demande d'adhésion à l'AMEE a bien été reçue."
        suite = "Après confirmation, vous compléterez votre dossier (éligibilité et pièces justificatives) dans votre espace."
    message = (
        f"{salutation(user.first_name)}\n\n"
        f"{intro}\n\n"
        f"Confirmez votre adresse email et choisissez votre mot de passe avec ce lien "
        f"(valable {jours} jours, à usage unique) :\n{lien_confirmation(user)}\n\n"
        f"{suite}\n\n"
        f"Si vous n'êtes pas à l'origine de cette demande, ignorez simplement cet email.\n\n"
        f"L'équipe AMEE"
    )
    return envoyer(
        TypeCourrier.CONFIRMATION_INSCRIPTION, user.email, "Confirmez votre adresse email - AMEE", message, utilisateur=user,
    )


@transaction.atomic
def activer_compte(user):
    """Appelé quand l'email est confirmé et le mot de passe choisi."""
    user.email_confirme_le = timezone.now()
    user.is_active = True
    user.save(update_fields=["email_confirme_le", "is_active"])

    if user.role == "POURVOYEUR":
        profil = getattr(user, "pourvoyeur_profile", None)
        if profil:
            # Fin du filtre par domaine: l'email confirmé suffit à ouvrir l'espace.
            from workflow.transitions import transition_status
            transition_status(
                profil,
                "VALIDE",
                reason="Email confirmé",
                field_name="statut_onboarding",
            )
            profil.est_verifie = True
            profil.save(update_fields=["est_verifie"])
