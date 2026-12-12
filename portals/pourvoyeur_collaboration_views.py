"""Vues des contacts, collaborations et retours pourvoyeur."""
"""Vues du parcours pourvoyeur : appels à mission, consultants, invitations et missions."""
from datetime import timedelta

from django.contrib.auth.decorators import login_required
from portals.decorators import portal_access_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from amee.mailing import absolute_url, salutation
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from interactions import services as contacts
from interactions.models import ContactRequest, DemandeContact
from interactions.services import DemandeImpossible
from missions.models import Mission, MissionApplication
from portals.forms import PourvoyeurProfileForm
from portals.models import Notification
from quality_control.forms import FeedbackForm
from quality_control.models import Feedback
from quality_control.restrictions import compte_restreint, MESSAGE_COMPTE_RESTREINT
from roster.models import ConsultantProfile


@login_required
@portal_access_required("consultant")
def mises_en_contact(request):
    demandes = (
        DemandeContact.objects.filter(destinataire=request.user)
        .select_related("demandeur__pourvoyeur_profile", "demandeur__profil_roster", "mission")
    )
    return render(request, "membres/contacts/liste.html", {
        "en_attente": [d for d in demandes if d.statut == "EN_ATTENTE"],
        "acceptees": [d for d in demandes if d.statut == "ACCEPTEE"],
        "historique": [d for d in demandes if d.statut in ("REFUSEE", "RETIREE")],
    })

@require_POST
@login_required
@portal_access_required("consultant")
def mise_en_contact_repondre(request, pk):
    demande = get_object_or_404(DemandeContact, pk=pk, destinataire=request.user)
    action = request.POST.get("action")

    entre_consultants = demande.demandeur.role == "CONSULTANT"
    try:
        if action == "accepter":
            contacts.repondre(demande, accepte=True)
            messages.success(
                request,
                "Demande acceptée: vous êtes en relation avec ce consultant." if entre_consultants
                else "Demande acceptée: le pourvoyeur d'emploi a maintenant accès à vos coordonnées et à votre CV public.",
            )
        elif action == "refuser":
            contacts.repondre(demande, accepte=False)
            messages.info(request, "Demande refusée. Rien n'a été partagé.")
        elif action == "retirer":
            contacts.retirer_acces(demande)
            messages.info(
                request,
                "Relation retirée." if entre_consultants
                else "Accès retiré: ce pourvoyeur d'emploi ne voit plus vos coordonnées.",
            )
        else:
            messages.error(request, "Action inconnue.")
            return redirect("mises_en_contact")
    except DemandeImpossible as erreur:
        messages.error(request, str(erreur))
        return redirect("mises_en_contact")

    if action in ("accepter", "refuser"):
        accepte = action == "accepter"
        if entre_consultants:
            lien_reponse = reverse("reseau_consultants")
            message_notification = (
                "Un consultant a accepté votre demande de mise en relation." if accepte
                else "Un consultant a décliné votre demande de mise en relation."
            )
            corps = f"{salutation(demande.demandeur.first_name)}\n\nVotre demande de mise en relation a été " + (
                "acceptée. Vous êtes désormais en relation sur la plateforme :\n" + absolute_url(lien_reponse)
                if accepte else "déclinée par le consultant."
            ) + "\n\nL'équipe AMEE"
        else:
            lien_reponse = reverse("pourvoyeur_expert_detail", args=[request.user.profil_roster.pk])
            message_notification = (
                "Un consultant a accepté votre demande de mise en relation." if accepte
                else "Un consultant a décliné votre demande de mise en relation."
            )
            corps = (
                f"{salutation(demande.demandeur.first_name)}\n\nVotre demande de mise en relation a été "
                + ("acceptée. Vous pouvez consulter les coordonnées et le CV du consultant depuis son profil :\n"
                   + absolute_url(lien_reponse)
                   if accepte else "déclinée par le consultant.")
                + "\n\nL'équipe AMEE"
            )
        Notification.objects.create(
            user=demande.demandeur, type="CONTACT_RESPONSE", message=message_notification, url=lien_reponse,
        )
        envoyer(
            TypeCourrier.MISE_EN_RELATION_REPONSE, demande.demandeur.email,
            "Réponse à votre demande de mise en relation - AMEE", corps, utilisateur=demande.demandeur,
        )

    return redirect("mises_en_contact")

@login_required
@portal_access_required("pourvoyeur")
def request_contact_pourvoyeur(request):

    if request.method != "POST":
        return redirect("pourvoyeur_missions")

    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_invitations")

    mission_id = request.POST.get("mission_id")
    consultant_id = request.POST.get("consultant_id")
    message = request.POST.get("message", "")

    mission = get_object_or_404(
        Mission,
        id=mission_id,
        pourvoyeur=request.user
    )

    profil = get_object_or_404(
        ConsultantProfile,
        id=consultant_id,
        statut="VALIDE",
        est_disponible=True,
    )

    if mission.statut != "ACTIVE":
        messages.error(request, "Cet appel à mission est clôturé.")
        return redirect("pourvoyeur_mission_detail", pk=mission.pk)

    # Un consultant en profil privé ne reçoit pas d'invitation, sauf s'il a lui-même postulé à cet appel.
    if profil.user.profil_prive and not mission.applications.filter(consultant=profil.user).exists():
        messages.error(request, "Ce consultant n'est pas joignable pour une invitation.")
        return redirect("pourvoyeur_mission_detail", pk=mission.pk)

    try:
        ContactRequest.objects.create(
            pourvoyeur=request.user,
            consultant=profil.user,
            mission=mission,
            message=message,
            initie_par="POURVOYEUR",
        )
        pourvoyeur_profile = getattr(request.user, "pourvoyeur_profile", None)

        nom_affiche = (
            pourvoyeur_profile.nom_entreprise
            if pourvoyeur_profile
            else request.user.get_full_name() or request.user.email
        )

        Notification.objects.create(
            user=profil.user,
            type="NEW_SOLLICITATION",
            message=f"{nom_affiche} vous invite à une mission.",
            url=reverse("sollicitations_list")
        )
 
    except IntegrityError:
        messages.warning(
            request,
            "Vous avez déjà invité ce consultant pour cet appel à mission."
        )

    return redirect("pourvoyeur_mission_detail", pk=mission.id)

@login_required
@portal_access_required("pourvoyeur")
def pourvoyeur_collaborations(request):

    mission_id = request.GET.get("mission")
    statut = request.GET.get("statut")

    contacts = (
        ContactRequest.objects
        .filter(mission__pourvoyeur=request.user)
        .select_related("mission", "consultant", "consultant__profil_roster")
    ).order_by('statut')

    if mission_id:
        contacts = contacts.filter(mission_id=mission_id)

    if statut:
        contacts = contacts.filter(statut=statut)

    contacts = list(contacts)
    maintenant = timezone.now()
    intervalle_relance = timedelta(hours=48)
    for contact in contacts:
        contact.relance_disponible = (
            contact.date_derniere_relance is None
            or maintenant - contact.date_derniere_relance >= intervalle_relance
        )

    applications = (
        MissionApplication.objects
        .filter(
            mission__pourvoyeur=request.user,
        )
        .select_related("mission", "consultant", "consultant__profil_roster")
        .order_by("statut", "-cree_le")
    )
    if mission_id:
        applications = applications.filter(mission_id=mission_id)
    candidature_statut = request.GET.get("candidature_statut", "")
    if candidature_statut in {"EN_ATTENTE", "RETENU", "REFUSE", "MISSION_CLOTUREE"}:
        applications = applications.filter(statut=candidature_statut)
    applications = list(applications)
    consultant_ids = {application.consultant_id for application in applications}
    mission_ids = {application.mission_id for application in applications}
    contacts_by_pair = {
        (contact.mission_id, contact.consultant_id): contact
        for contact in ContactRequest.objects.filter(mission_id__in=mission_ids, consultant_id__in=consultant_ids)
    }
    for application in applications:
        application.contact_request = contacts_by_pair.get((application.mission_id, application.consultant_id))
    applications_by_pair = {
        (application.mission_id, application.consultant_id): application for application in applications
    }
    for contact in contacts:
        contact.application = applications_by_pair.get((contact.mission_id, contact.consultant_id))
    applications = [application for application in applications if not application.contact_request]

    demandes_directes = (
        DemandeContact.objects
        .filter(demandeur=request.user)
        .select_related("destinataire", "destinataire__profil_roster", "mission")
        .order_by("statut", "-cree_le")
    )
    if mission_id:
        demandes_directes = demandes_directes.filter(mission_id=mission_id)
    demande_statut = request.GET.get("demande_statut", "")
    if demande_statut in {"EN_ATTENTE", "ACCEPTEE", "REFUSEE", "RETIREE"}:
        demandes_directes = demandes_directes.filter(statut=demande_statut)

    missions = request.user.missions.all().order_by("-cree_le")

    return render(
        request,
        "pourvoyeurs/collaborations/collaborations.html",
        {
            "contacts": contacts,
            "applications": applications,
            "demandes_directes": demandes_directes,
            "missions": missions,
            "selected_mission": mission_id,
            "selected_statut": statut,
            "selected_demande_statut": demande_statut,
            "selected_candidature_statut": candidature_statut,
        },
    )

@login_required
@portal_access_required("pourvoyeur")
@require_POST
def relancer_consultant(request, pk):

    contact = get_object_or_404(
        ContactRequest,
        pk=pk,
        mission__pourvoyeur=request.user,
    )

    if compte_restreint(request.user):
        messages.error(request, MESSAGE_COMPTE_RESTREINT)
        return redirect("pourvoyeur_invitations")

    # uniquement si en attente
    if contact.statut != "ENVOYE":
        messages.warning(
            request,
            "Cette demande ne peut plus être relancée."
        )
        return redirect("pourvoyeur_invitations")

    # -------------------------
    # Anti spam : 48h
    # -------------------------
    if contact.date_derniere_relance:

        delta = timezone.now() - contact.date_derniere_relance
        limite = timedelta(hours=48)

        if delta < limite:

            heures_restantes = max(1, int((limite - delta).total_seconds() // 3600))

            messages.warning(
                request,
                f"Relance déjà envoyée. "
                f"Vous pourrez relancer à nouveau dans environ "
                f"{heures_restantes} h."
            )

            return redirect("pourvoyeur_invitations")

    # -------------------------
    # Envoi relance
    # -------------------------
    contact.date_derniere_relance = timezone.now()
    contact.nb_relances += 1
    contact.save()

    contact.consultant.email_user(
        subject="Rappel – Demande AMEE en attente",
        message=f"""
Bonjour,

Une demande concernant la mission
« {contact.mission.titre} »
attend toujours votre réponse.

Merci de vous connecter à votre espace AMEE
pour accepter ou refuser cette collaboration.

Equipe AMEE
"""
    )

    messages.info(request, "Relance envoyée au consultant.")

    return redirect("pourvoyeur_invitations")

@login_required
@portal_access_required("pourvoyeur")
def donner_feedback(request, pk, source="contact"):  # la route sans « source » (lien de l'e-mail de retour) vaut « contact »

    if source == "contact":

        contact = get_object_or_404(
            ContactRequest,
            pk=pk,
            pourvoyeur=request.user
        )

        if contact.statut != "MISSION_TERMINEE":
            messages.warning(
                request,
                "Le feedback est disponible uniquement après la fin de mission."
            )
            return redirect("pourvoyeur_collaborations")

        if hasattr(contact, "feedback"):
            messages.info(request, "Un feedback a déjà été soumis.")
            return redirect("pourvoyeur_collaborations")

        mission = contact.mission
        consultant = contact.consultant

    elif source == "application":

        application = get_object_or_404(
            MissionApplication,
            pk=pk,
            mission__pourvoyeur=request.user
        )

        if hasattr(application, "feedback"):
            messages.info(request, "Un feedback a déjà été soumis.")
            return redirect("pourvoyeur_collaborations")

        mission = application.mission
        consultant = application.consultant

    if request.method == "POST":
        if compte_restreint(request.user):
            messages.error(request, MESSAGE_COMPTE_RESTREINT)
            return redirect("pourvoyeur_feedback_list")

        form = FeedbackForm(request.POST)

        if form.is_valid():

            feedback = form.save(commit=False)
            feedback.pourvoyeur = request.user

            if source == "contact":
                feedback.contact_request = contact
            else:
                feedback.application = application

            feedback.save()

            messages.success(request, "Merci pour votre évaluation.")
            return redirect("pourvoyeur_collaborations")

    else:
        form = FeedbackForm()

    return render(
        request,
        "pourvoyeurs/quality/feedback_form.html",
        {
            "form": form,
            "mission": mission,
            "consultant": consultant,
            "notes": FeedbackForm.NOTES,
        }
    )

@login_required
@portal_access_required("pourvoyeur")
def pourvoyeur_feedback_list(request):
    from django.contrib.contenttypes.models import ContentType
    from portals.listes import choix, pagine, puces
    from workflow.models import StatusTransitionHistory

    feedbacks = list(
        Feedback.objects
        .filter(pourvoyeur=request.user)
        .select_related(
            "contact_request__mission", "contact_request__consultant",
            "application__mission", "application__consultant",
        )
    )
    a_donner = list(ContactRequest.objects.filter(
        mission__pourvoyeur=request.user, statut="MISSION_TERMINEE", feedback__isnull=True
    ).select_related("mission", "consultant"))

    # Date de fin de mission : dernier passage à « Mission terminée » dans l'historique, quand il existe.
    ids = [c.pk for c in a_donner] + [f.contact_request_id for f in feedbacks if f.contact_request_id]
    termine_le = {}
    for h in StatusTransitionHistory.objects.filter(
        content_type=ContentType.objects.get_for_model(ContactRequest), object_id__in=ids,
        field_name="statut", new_value="MISSION_TERMINEE",
    ).order_by("created_at"):
        termine_le[h.object_id] = h.created_at

    lignes = []
    for c in a_donner:
        lignes.append({"consultant": c.consultant, "mission": c.mission, "termine_le": termine_le.get(c.pk),
                       "tri": termine_le.get(c.pk) or c.cree_le, "donne": False, "note": None,
                       "contact_pk": c.pk, "feedback_pk": None})
    for f in feedbacks:
        lignes.append({"consultant": f.consultant, "mission": f.mission,
                       "termine_le": termine_le.get(f.contact_request_id), "tri": termine_le.get(f.contact_request_id) or f.cree_le,
                       "donne": True, "note": f.note, "contact_pk": None, "feedback_pk": f.pk})

    total = len(lignes)
    consultants = sorted({(l["consultant"].pk, l["consultant"].get_full_name()) for l in lignes}, key=lambda x: x[1])
    statuts = {"a_donner": "À donner", "donne": "Donné"}
    statut = choix(request, "statut", statuts)
    if statut:
        lignes = [l for l in lignes if l["donne"] == (statut == "donne")]
    consultant = request.GET.get("consultant", "")
    if consultant.isdecimal():
        lignes = [l for l in lignes if l["consultant"].pk == int(consultant)]
    tris = [("recent", "Mission la plus récente"), ("ancien", "Mission la plus ancienne")]
    tri = choix(request, "tri", dict(tris), "recent")
    lignes.sort(key=lambda l: l["tri"], reverse=(tri == "recent"))

    noms = {str(pk): nom for pk, nom in consultants}
    page = pagine(request, lignes)
    return render(request, "pourvoyeurs/quality/feedback_list.html", {
        "lignes": list(page), "page_obj": page, "total": total, "a_donner_total": len(a_donner),
        "statuts": statuts, "statut": statut, "consultants": consultants, "tris": tris, "tri": tri,
        "puces": puces(request, [("statut", "Statut", lambda v: statuts.get(v)),
                                 ("consultant", "Consultant", lambda v: noms.get(v))]),
        "reinitialiser": request.path
    })

@login_required
@portal_access_required("pourvoyeur")
def pourvoyeur_feedback_detail(request, pk):

    feedback = get_object_or_404(
        Feedback,
        pk=pk,
        pourvoyeur=request.user
    )

    return render(
        request,
        "pourvoyeurs/quality/feedback_detail.html",
        {"feedback": feedback},
    )

@login_required
@portal_access_required("pourvoyeur")
def pourvoyeur_profile_settings(request):

    profile = request.user.pourvoyeur_profile

    if request.method == "POST":
        form = PourvoyeurProfileForm(request.POST,request.FILES,  instance=profile)

        if form.is_valid():
            form.save()
            messages.success(request, "Profil mis à jour.")
            return redirect("pourvoyeur_profile_settings")
    else:
        form = PourvoyeurProfileForm(instance=profile)

    return render(
        request,
        "pourvoyeurs/profile/settings.html",
        {"form": form},
    )

