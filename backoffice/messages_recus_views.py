"""Messages reçus par le formulaire de contact : le Bureau les voit et suit lesquels ont été traités.

L'application n'envoie aucune réponse : on répond par e-mail, depuis la boîte habituelle. « Répondu » est un
simple repère de suivi.

Un spam n'est pas supprimé : il est signalé. Son expéditeur est bloqué (ses prochains messages sont ignorés en
silence) et tout reste visible dans l'onglet « Spams », d'où le Bureau peut annuler.
"""
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from amee.access import area_required
from web_public.forms import OBJETS_CONTACT
from web_public.models import ExpediteurBloque, MessageContact


@area_required("bureau")
def messages_recus(request):
    statut = request.GET.get("statut", "")
    objet = request.GET.get("objet", "")
    recherche = request.GET.get("q", "").strip()

    liste = MessageContact.objects.all()
    if statut in dict(MessageContact.STATUT_CHOICES):
        liste = liste.filter(statut=statut)
    else:
        liste = liste.exclude(statut=MessageContact.SPAM)   # les spams ne se mêlent pas aux vrais messages
    if objet in OBJETS_CONTACT:
        liste = liste.filter(objet__startswith=objet)
    if recherche:
        liste = liste.filter(
            Q(nom__icontains=recherche) | Q(prenom__icontains=recherche) | Q(email__icontains=recherche) | Q(message__icontains=recherche)
        )

    comptes = {valeur: MessageContact.objects.filter(statut=valeur).count() for valeur, _ in MessageContact.STATUT_CHOICES}
    total = sum(n for valeur, n in comptes.items() if valeur != MessageContact.SPAM)
    page = Paginator(liste, 25).get_page(request.GET.get("page"))
    requete = request.GET.copy()
    requete.pop("page", None)
    return render(request, "backoffice/messages_recus/liste.html", {
        "page": page, "statut": statut, "objet": objet, "recherche": recherche,
        "statuts": MessageContact.STATUT_CHOICES, "objets": OBJETS_CONTACT,
        "statuts_comptes": [(valeur, libelle, comptes[valeur]) for valeur, libelle in MessageContact.STATUT_CHOICES],
        "comptes": comptes, "total": total, "requete": requete.urlencode(),
        "bloques": ExpediteurBloque.objects.count() if statut == MessageContact.SPAM else 0,
    })


@area_required("bureau")
def message_recu_detail(request, pk):
    message = get_object_or_404(MessageContact, pk=pk)
    if message.statut == MessageContact.NOUVEAU:   # l'ouvrir suffit à le sortir de « Nouveau »
        message.statut = MessageContact.LU
        message.lu_le = timezone.now()
        message.save(update_fields=["statut", "lu_le"])
    return render(request, "backoffice/messages_recus/detail.html", {"message_recu": message})


@require_POST
@area_required("bureau")
def message_recu_action(request, pk):
    message = get_object_or_404(MessageContact, pk=pk)
    action = request.POST.get("action")
    if action == "repondu":
        message.statut = MessageContact.REPONDU
        message.repondu_le = timezone.now()
        message.repondu_par = request.user
        message.save(update_fields=["statut", "repondu_le", "repondu_par"])
        messages.success(request, "Message marqué comme répondu.")
    elif action == "a_traiter":
        message.statut = MessageContact.LU
        message.repondu_le = None
        message.repondu_par = None
        message.save(update_fields=["statut", "repondu_le", "repondu_par"])
        messages.success(request, "Message remis « à traiter ».")
    elif action == "spam":
        # Signaler un spammeur : son adresse est bloquée et tous ses messages passent dans l'onglet « Spams ».
        ExpediteurBloque.objects.get_or_create(email=message.email, defaults={"bloque_par": request.user})
        MessageContact.objects.filter(email__iexact=message.email).update(statut=MessageContact.SPAM)
        messages.success(request, f"Signalé comme spam : {message.email} est bloqué, ses prochains messages sont ignorés. "
                                  "Vous pouvez annuler depuis l'onglet « Spams ».")
        return redirect("bo_messages_recus")
    elif action == "pas_spam":
        # Annuler : l'adresse est débloquée et ses messages redeviennent des messages « Lu ».
        ExpediteurBloque.objects.filter(email=message.email.lower()).delete()
        MessageContact.objects.filter(email__iexact=message.email, statut=MessageContact.SPAM).update(statut=MessageContact.LU)
        messages.success(request, f"{message.email} n'est plus bloqué : ses messages sont revenus dans la liste.")
        return redirect("bo_message_recu_detail", pk=message.pk)
    elif action == "supprimer":
        # Effacement définitif (demande de la personne) : le blocage éventuel de l'adresse n'est pas touché.
        message.delete()
        messages.success(request, "Message supprimé définitivement.")
        return redirect("bo_messages_recus")
    else:
        messages.error(request, "Action inconnue.")
    return redirect("bo_message_recu_detail", pk=message.pk)
