"""Espaces de l'application: où se trouve la personne, et lesquels elle peut ouvrir.

Principe (docs/conception/identite-visibilite-acces.md): le gabarit d'une page dépend de l'**espace** dans lequel
on se trouve (déterminé par l'URL), jamais du rôle. Le droit d'entrer dans la gestion est un accès à part,
`acces_gestion`, qui peut être accordé à une personne dont l'identité reste consultant, membre ou pourvoyeur.
"""
from django.urls import reverse

from amee.access import has_area_access, role_gestion

MEMBRE = "membre"
POURVOYEUR = "pourvoyeur"
GESTION = "gestion"

LIBELLES = {
    MEMBRE: "Mon espace",
    POURVOYEUR: "Mon espace",
    GESTION: "Gestion",
}
ACCUEILS = {
    MEMBRE: "portal_dashboard",
    POURVOYEUR: "pourvoyeur-dashboard",
    GESTION: "bo_dashboard",
}
GABARITS = {
    MEMBRE: "base_espace.html",
    POURVOYEUR: "base_pourvoyeur.html",
    GESTION: "backoffice/base.html",
}


def acces_gestion(user):
    """La personne peut-elle entrer dans le backoffice ? Oui si elle a un rôle dans le groupe de gestion."""
    return has_area_access(user, "bureau")


def espace_personnel(user):
    """Espace propre à l'identité de la personne (membre ou pourvoyeur), ou None si elle n'en a pas."""
    if not user.is_authenticated or not user.is_active or not getattr(user, "is_active_account", True):
        return None
    if user.role == "POURVOYEUR":
        return POURVOYEUR
    adhesion = getattr(user, "membership", None)
    if adhesion is not None and adhesion.est_membre_actif:
        return MEMBRE
    return None


# Situations d'une personne dans son espace membre (docs/conception/navigation-membre-consultant.md).
CANDIDAT = "CANDIDAT"                    # compte confirmé, adhésion pas encore active (rôle VISITEUR)
MEMBRE_ACTIF = "MEMBRE_ACTIF"            # adhésion active, pas de candidature au roster
CANDIDAT_ROSTER = "CANDIDAT_ROSTER"      # candidature au roster commencée, refusée ou en évaluation
CONSULTANT = "CONSULTANT"                # profil consultant validé


def situation(user):
    """Situation de la personne dans l'espace membre, ou None (pourvoyeur, anonyme, compte sans adhésion).

    Elle pilote le menu : on affiche ce qui sert maintenant, sans entrées grisées. Les accès sont contrôlés côté
    serveur (`portal_access_required`), le menu n'est jamais la seule protection.
    """
    if not user.is_authenticated or user.role == "POURVOYEUR":
        return None
    if user.role == "VISITEUR":
        return CANDIDAT
    adhesion = getattr(user, "membership", None)
    if adhesion is None or not adhesion.est_membre_actif:
        return None
    profil = getattr(user, "profil_roster", None)
    if profil is None:
        return MEMBRE_ACTIF
    return CONSULTANT if profil.statut == "VALIDE" else CANDIDAT_ROSTER


def espace_de_la_page(path):
    """Espace d'une page d'après son URL: le backoffice est la gestion, le reste est l'espace personnel."""
    return GESTION if path.startswith("/backoffice/") else None


def gabarit_espace(user, gestion=False):
    """Gabarit de base d'une page partagée, selon l'espace où elle est affichée."""
    if gestion:
        return GABARITS[GESTION]
    return GABARITS[POURVOYEUR] if user.role == "POURVOYEUR" else GABARITS[MEMBRE]


def espaces_disponibles(user):
    """Espaces que la personne peut ouvrir, dans l'ordre d'affichage (espace personnel puis gestion)."""
    espaces = []
    personnel = espace_personnel(user)
    if personnel:
        espaces.append(personnel)
    if user.is_authenticated and user.is_active and acces_gestion(user):
        espaces.append(GESTION)
    return espaces


def contexte_espaces(request):
    """Variables des gabarits: `espaces` (liste pour la bascule) et `espace_actif`."""
    user = request.user
    if not user.is_authenticated:
        return {}
    disponibles = espaces_disponibles(user)
    role = role_gestion(user) if GESTION in disponibles else None
    if len(disponibles) < 2:
        return {"role_gestion": role, "espaces": [], "espace_actif": disponibles[0] if disponibles else None, "situation": situation(user)}
    actif = GESTION if espace_de_la_page(request.path) == GESTION else disponibles[0]
    return {
        "role_gestion": role,
        "espace_actif": actif,
        "situation": situation(user),
        "espaces": [
            {"code": code, "libelle": LIBELLES[code], "url": reverse(ACCUEILS[code]), "actif": code == actif}
            for code in disponibles
        ],
    }
