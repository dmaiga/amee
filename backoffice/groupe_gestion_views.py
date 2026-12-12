"""Groupe de gestion : qui entre dans la gestion et avec quel rôle (SUPERADMIN seulement, chaque changement journalisé)."""
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from accounts.models import AccesGestion, User
from amee.access import SUPERADMIN, superadmin_required
from audit.services import enregistrer_evenement

ROLES = dict(AccesGestion.ROLES)


def _journaliser(acces, action, acteur, avant=None):
    enregistrer_evenement(
        domaine="GESTION", action=action, objet=acces, acteur=acteur,
        instantane={"personne": acces.user.email, "role": acces.role, "actif": acces.actif},
        details={"role_avant": avant} if avant else {},
    )


def _dernier_superadmin(acces):
    """Vrai si `acces` est le seul SUPERADMIN actif : on ne peut ni le retirer ni le rétrograder."""
    return (acces.role == SUPERADMIN and acces.actif
            and not AccesGestion.objects.filter(role=SUPERADMIN, actif=True).exclude(pk=acces.pk).exists())


@superadmin_required
def groupe(request):
    return render(request, "backoffice/groupe_gestion.html", {
        "acces": AccesGestion.objects.select_related("user").order_by("-actif", "user__last_name", "user__first_name"),
        "roles": [(code, libelle, AccesGestion.DESCRIPTIONS[code]) for code, libelle in AccesGestion.ROLES],
    })


@superadmin_required
@require_POST
@transaction.atomic
def ajouter(request):
    email = request.POST.get("email", "").strip()
    role = request.POST.get("role", "")
    personne = User.objects.filter(email__iexact=email, is_active=True).first()
    if role not in ROLES:
        messages.error(request, "Choisissez un rôle de gestion.")
    elif personne is None:
        messages.error(request, "Aucun compte actif ne correspond à cette adresse : la personne doit déjà avoir un compte.")
    else:
        acces, cree = AccesGestion.objects.get_or_create(user=personne, defaults={"role": role})
        if cree:
            _journaliser(acces, "acces_accorde", request.user)
            messages.success(request, f"{personne.get_full_name() or personne.email} rejoint le groupe de gestion : {ROLES[role]}.")
        elif not acces.actif:
            avant, acces.role, acces.actif = acces.role, role, True
            acces.save()
            _journaliser(acces, "acces_retabli", request.user, avant)
            messages.success(request, f"L'accès de {personne.get_full_name() or personne.email} est rétabli : {ROLES[role]}.")
        else:
            messages.info(request, "Cette personne fait déjà partie du groupe : changez son rôle dans la liste.")
    return redirect("bo_groupe_gestion")


@superadmin_required
@require_POST
@transaction.atomic
def modifier(request, acces_id):
    acces = get_object_or_404(AccesGestion.objects.select_for_update().select_related("user"), pk=acces_id)
    action = request.POST.get("action", "")
    nom = acces.user.get_full_name() or acces.user.email
    if acces.user_id == request.user.pk:
        messages.error(request, "Vous ne pouvez pas modifier votre propre accès : demandez-le à un autre administrateur.")
    elif action == "role" and request.POST.get("role") in ROLES:
        nouveau = request.POST["role"]
        if nouveau != acces.role:
            if _dernier_superadmin(acces):
                messages.error(request, "C'est le seul administrateur système : nommez-en un autre avant de changer son rôle.")
            else:
                avant, acces.role = acces.role, nouveau
                acces.save()
                _journaliser(acces, "role_change", request.user, avant)
                messages.success(request, f"{nom} : {ROLES[nouveau]}.")
    elif action == "retirer" and acces.actif:
        if _dernier_superadmin(acces):
            messages.error(request, "C'est le seul administrateur système : nommez-en un autre avant de retirer son accès.")
        else:
            acces.actif = False
            acces.save()
            _journaliser(acces, "acces_retire", request.user)
            messages.success(request, f"{nom} n'a plus accès à la gestion.")
    elif action == "retablir" and not acces.actif:
        acces.actif = True
        acces.save()
        _journaliser(acces, "acces_retabli", request.user)
        messages.success(request, f"L'accès de {nom} est rétabli.")
    return redirect("bo_groupe_gestion")
