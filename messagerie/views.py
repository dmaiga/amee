from functools import wraps

from django.contrib import messages as flash
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.formats import date_format
from django.views.decorators.cache import never_cache

from accounts.models import User
from amee.espaces import gabarit_espace
from interactions.services import sont_bloques
from messagerie import services
from messagerie.forms import MessageForm
from portals.decorators import portal_access_required

NB_MESSAGES_AFFICHES = 200


def acces_messagerie(view):
    """Consultants (adhésion active) et pourvoyeurs; les autres rôles, dont le Bureau, n'y ont pas accès."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        niveau = {"POURVOYEUR": "pourvoyeur", "CONSULTANT": "member"}.get(request.user.role)
        if niveau is None:
            raise PermissionDenied
        return portal_access_required(niveau)(view)(request, *args, **kwargs)

    return wrapper


def _horodatage(valeur):
    return date_format(timezone.localtime(valeur), "d/m/Y H:i")


def _jour_heure(valeur):
    local = timezone.localtime(valeur)
    return date_format(local, "d/m/Y"), date_format(local, "H:i")


def _message_json(message, moi):
    jour, heure = _jour_heure(message.cree_le)
    return {
        "id": message.pk,
        "moi": message.auteur_id == moi.pk,
        "texte": message.texte,
        "date": _horodatage(message.cree_le),
        "jour": jour, "heure": heure,
        "fichier": {"nom": message.nom_fichier or "Pièce jointe", "url": message.fichier.url} if message.fichier else None,
    }


def _extrait(message):
    if message is None:
        return ""
    return message.texte[:80] if message.texte else f"Pièce jointe : {message.nom_fichier}"


def _conversation_ou_404(moi, autre):
    if autre.pk == moi.pk or sont_bloques(moi, autre) or not services.peut_utiliser(autre):
        raise Http404
    conversation = services.conversation_entre(moi, autre, creer=services.relation_active(moi, autre))
    if conversation is None:
        raise Http404
    return conversation, services.peut_ecrire(moi, autre)


def _contexte_liste(request, actif=None):
    """Colonne des conversations (commune à la liste et au fil) : seulement celles qui ont au moins un message."""
    conversations, _ = services.resume_conversations(request.user)
    conversations = [c for c in conversations if c["dernier"] is not None]
    q = request.GET.get("q", "").strip().lower()
    non_lus_seulement = request.GET.get("non_lus") == "1"
    total_non_lus = sum(1 for c in conversations if c["non_lus"])
    suivant = next((c["autre"].pk for c in conversations if c["non_lus"] and c["autre"].pk != actif), None)
    if q:
        from messagerie.models import Message
        ids_avec_mot = set(Message.objects.filter(texte__icontains=q).values_list("conversation__participant_a_id", "conversation__participant_b_id"))
        ids_autres = {a for pair in ids_avec_mot for a in pair}
        conversations = [c for c in conversations if q in c["nom"].lower() or c["autre"].pk in ids_autres]
    if non_lus_seulement:
        conversations = [c for c in conversations if c["non_lus"]]
    return {
        "base_template": gabarit_espace(request.user),
        "conversations": conversations, "actif": actif, "suivant_non_lu": suivant,
        "choix_nouveau": services.choix_nouveau_message(request.user),
        "q": request.GET.get("q", "").strip(), "non_lus_seulement": non_lus_seulement, "total_non_lus": total_non_lus,
    }


@never_cache
@acces_messagerie
def liste(request):
    return render(request, "messagerie/liste.html", _contexte_liste(request))


@never_cache
@acces_messagerie
def fil(request, user_id):
    moi = request.user
    autre = get_object_or_404(User, pk=user_id)
    conversation, ouverte = _conversation_ou_404(moi, autre)

    form = MessageForm(request.POST or None, request.FILES or None)
    if request.method == "POST":
        if form.is_valid():
            try:
                services.envoyer(conversation, moi, form.cleaned_data.get("texte", ""), form.cleaned_data.get("fichier"))
            except services.MessagerieImpossible as erreur:
                flash.error(request, str(erreur))
            else:
                if request.POST.get("suivant") == "1":
                    suivant = _contexte_liste(request, actif=autre.pk)["suivant_non_lu"]
                    if suivant:
                        return redirect("messagerie_fil", user_id=suivant)
                return redirect("messagerie_fil", user_id=autre.pk)

    services.marquer_lus(conversation, moi)
    recents = list(conversation.messages.order_by("-cree_le", "-pk")[:NB_MESSAGES_AFFICHES])[::-1]
    contexte = _contexte_liste(request, actif=autre.pk)
    contexte.update({
        "autre": autre, "nom_autre": services.nom_affiche(autre),
        "ouverte": ouverte, "raison": services.raison_lecture_seule(moi, autre), "form": form,
        "fil": [_message_json(m, moi) for m in recents],
        "dernier_id": recents[-1].pk if recents else 0,
    })
    return render(request, "messagerie/fil.html", contexte)


def _json(donnees):
    reponse = JsonResponse(donnees)
    reponse["Cache-Control"] = "private, no-store"
    return reponse


@acces_messagerie
def api_etat(request):
    moi = request.user
    conversations, _ = services.resume_conversations(moi)
    conversations = [ligne for ligne in conversations if ligne["dernier"] is not None]
    return _json({
        "non_lus": services.nombre_non_lus(moi),
        "conversations": [{
            "id": ligne["autre"].pk, "nom": ligne["nom"], "extrait": _extrait(ligne["dernier"]),
            "non_lus": ligne["non_lus"], "date": _horodatage(ligne["date"]),
            "url": f"/messagerie/avec/{ligne['autre'].pk}/",
        } for ligne in conversations],
    })


@acces_messagerie
def api_nouveaux(request, user_id):
    moi = request.user
    autre = get_object_or_404(User, pk=user_id)
    conversation, ouverte = _conversation_ou_404(moi, autre)
    apres = int(request.GET["apres"]) if request.GET.get("apres", "").isdecimal() else 0
    nouveaux = list(conversation.messages.filter(pk__gt=apres).order_by("cree_le", "pk"))
    services.marquer_lus(conversation, moi)
    return _json({"messages": [_message_json(m, moi) for m in nouveaux], "ouverte": ouverte})
