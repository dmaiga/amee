"""Suivi de la file d'e-mails (réservé au SUPERADMIN, comme les paramètres du site)."""
from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from amee.access import area_required
from courrier.models import EmailEnFile, TypeCourrier


@area_required("administration")
def courrier_file(request):
    statuts = EmailEnFile.Statut
    comptes = dict(EmailEnFile.objects.values_list("statut").annotate(n=Count("id")))
    par_type = {}
    for type_courrier, statut, n in EmailEnFile.objects.values_list("type", "statut").annotate(n=Count("id")):
        par_type.setdefault(type_courrier, {})[statut] = n
    lignes_types = [
        {"libelle": libelle, **{s: par_type.get(code, {}).get(s, 0) for s in ("EN_ATTENTE", "ENVOYE", "ECHEC")}}
        for code, libelle in TypeCourrier.choices if code in par_type
    ]
    echecs = EmailEnFile.objects.filter(statut=statuts.ECHEC).order_by("-cree_le")[:50]
    contexte = {
        "comptes": {s.value: comptes.get(s.value, 0) for s in statuts},
        "statuts": statuts.choices,
        "lignes_types": lignes_types,
        "echecs": echecs,
    }
    return render(request, "backoffice/courrier/file.html", contexte)


@area_required("administration")
@require_POST
def courrier_action(request, pk):
    mail = get_object_or_404(EmailEnFile, pk=pk, statut=EmailEnFile.Statut.ECHEC)
    action = request.POST.get("action")
    if action == "remettre":
        mail.statut, mail.tentatives = EmailEnFile.Statut.EN_ATTENTE, 0
        mail.prochain_essai_le = timezone.now()
        mail.save(update_fields=["statut", "tentatives", "prochain_essai_le"])
        messages.success(request, "E-mail remis en file : il partira au prochain passage.")
    elif action == "abandonner":
        mail.delete()
        messages.success(request, "E-mail abandonné et retiré du journal.")
    return redirect("bo_courrier")
