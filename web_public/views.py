import logging

from django.conf import settings
from django.contrib import messages
from amee.courrier import envoyer
from courrier.models import TypeCourrier
from django.db.models import Count, F, Q
from django.shortcuts import render, get_object_or_404, redirect
from django.http import FileResponse, Http404, HttpResponse
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.utils import translation
from django.core.paginator import Paginator
from django.utils.html import strip_tags


from cms.models import Gallery, Article, Opportunity, Mandat, BoardMembership, Resource, Video
from memberships.models import Membership
from organizations.models import Organization
from portals.models import PourvoyeurProfile
from roster.models import ConsultantProfile
from roster import reglement
from amee import antiabus
from web_public.context_processors import parametres
from web_public import newsletter
from web_public.forms import ContactForm, NewsletterForm

logger = logging.getLogger(__name__)


def robots_txt(request):
    """Allow public pages while keeping authenticated and private paths out of crawlers."""
    sitemap_url = f"{settings.SITE_URL.rstrip('/')}{reverse('sitemap')}"
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /admin/\n"
        "Disallow: /backoffice/\n"
        "Disallow: /portals/\n"
        "Disallow: /login/\n"
        "Disallow: /inscription/\n"
        "Disallow: /candidature/\n"
        "Disallow: /password-reset/\n"
        "Disallow: /reset/\n"
        "Disallow: /media/\n"
        "Disallow: /fichiers/\n"
        "Disallow: /web/newsletter/\n"
        "Disallow: /web/roster/\n"
        f"Sitemap: {sitemap_url}\n"
    )
    return HttpResponse(content, content_type="text/plain; charset=utf-8")


def reglement_roster(request):
    """Version du règlement acceptée dans le parcours roster."""
    if not settings.DEBUG and not settings.ROSTER_REGLEMENT_APPROUVE:
        raise Http404
    return render(request, "web_public/roster/reglement.html", {
        "version": reglement.VERSION,
        "approuve": settings.ROSTER_REGLEMENT_APPROUVE,
    })


def politique_confidentialite(request):
    return render(request, "web_public/legal/politique_confidentialite.html")


def conditions_utilisation(request):
    return render(request, "web_public/legal/cgu.html")


def offres_ouvertes():
    """Offres publiques non expirées: d'abord celles qui ont une date limite (la plus proche en premier),
    puis celles sans date limite, qui restent ouvertes tant que le Bureau ne les retire pas."""
    return (
        Opportunity.objects.visibles().filter(reserve_aux_membres=False)
        .filter(Q(date_limite__gte=timezone.now().date()) | Q(date_limite__isnull=True))
        .order_by(F("date_limite").asc(nulls_last=True))
    )


def fcfa(montant):
    """5000 -> « 5 000 FCFA » (espace insécable fine)."""
    return f"{montant:,}".replace(",", "\u202f") + " FCFA"
def _avec_photos(galeries):
    """Ajoute le nombre de photos de chaque album en une seule requête (et non une par album)."""
    return galeries.annotate(nb_photos=Count('photos', filter=Q(photos__supprime_le__isnull=True)))


def acceuil(request):
    # « À la une » place un album en premier ; les autres figurent aussi (6 albums au plus)
    galeries_accueil = _avec_photos(Gallery.objects.filter(publie=True)).order_by('-is_featured', '-created_at').prefetch_related('videos')[:6]
    # À la une d'abord (entre deux « à la une », le plus récent), puis les plus récents
    latest_articles = list(Article.objects.visibles().order_by('-a_la_une', '-date_publication')[:10])
    active_opps = offres_ouvertes()[:3]
    partenaires = Organization.objects.filter(est_affilie=True, est_actif=True)

    return render(request, 'web_public/home.html', {
        'featured_article': latest_articles[0] if latest_articles else None,
        'other_articles': latest_articles[1:],
        'fil_articles': latest_articles,
        'videos': list(Video.publiees()[:8]),
        'galeries_accueil': galeries_accueil,
        'active_opps': active_opps,
        'partenaires': partenaires,
    })


def gallery_list(request):
    galleries = _avec_photos(Gallery.objects.filter(publie=True)).order_by('-is_featured', '-created_at').prefetch_related('videos')
    return render(request, 'web_public/gallery/list.html', {
        'galleries': galleries,
        'videos': list(Video.publiees()),
    })

def gallery_detail(request, slug):
    gallery = get_object_or_404(
        Gallery.objects.filter(publie=True).filter(Q(slug_fr=slug) | Q(slug_en=slug))
    )
    language = "en" if (
        gallery.title_en and gallery.slug_en and slug == gallery.slug_en
        and slug != gallery.slug_fr
    ) else "fr"
    if slug == gallery.slug_en and language == "fr" and gallery.slug_fr:
        return redirect("public_gallery_detail", slug=gallery.slug_fr, permanent=True)
    photos = list(gallery.photos.all().order_by('pk'))
    videos = list(gallery.videos.filter(publie=True))
    autres = (
        Gallery.objects.filter(publie=True).exclude(pk=gallery.pk)
        .order_by('-created_at')
        .prefetch_related('photos', 'videos')[:8]
    )
    request.LANGUAGE_CODE = language
    with translation.override(language):
        return render(request, 'web_public/gallery/detail.html', {
            'gallery': gallery,
            'photos': photos,
            'videos': videos,
            'autres_galeries': autres,
            'seo_language': language,
            'seo_og_locale': 'en_US' if language == 'en' else 'fr_ML',
        })


def about_association(request):

    mandat_actif = Mandat.objects.filter(actif=True).first()
    
    president = None
    membres_bureau = []
    total_bureau = 0

    if mandat_actif:
        # 1. queryset complet
        membres_qs = BoardMembership.objects.filter(
            mandat=mandat_actif
        ).select_related('membership__user', 'role')

        # 2. président AVANT slice
        president = membres_qs.filter(
            role__titre__icontains="Président"
        ).first()

        # 3. ensuite seulement slice
        membres_bureau = membres_qs.order_by('role__ordre')[:8]
        total_bureau = membres_qs.count()

    stats = {
        "membres_actifs": Membership.objects.filter(statut="VALIDE").count(),
        "consultants_actifs": ConsultantProfile.objects.filter(statut="VALIDE").count(),
        "organisations_actifs": Organization.objects.filter(est_actif=True).count(),
    }

    context = {
        'stats': stats,
        'total_bureau': total_bureau,
        'mandat': mandat_actif,
        'president': president,
        'membres_bureau': membres_bureau,
        'partenaires': Organization.objects.filter(est_affilie=True, est_actif=True),
        'pourvoyeurs': PourvoyeurProfile.objects.filter(statut_onboarding="VALIDE"),
        'date_creation': parametres().date_creation,
        'siege': "Hamdallaye ACI 2000, Bamako, Mali",
    }

    return render(request, 'web_public/about_association.html', context)



def organization_detail(request, pk):
    organization = get_object_or_404(Organization, pk=pk, est_affilie=True)
    autres = (
        Organization.objects.filter(est_affilie=True, est_actif=True)
        .exclude(pk=organization.pk)
        .order_by('nom')[:4]
    )
    return render(request, 'web_public/organization_detail.html', {
        'organization': organization,
        'autres_bureaux': autres,
    })


def board_list(request):
    """Affiche le bureau exécutif en isolant le président."""
    mandat_actif = Mandat.objects.filter(actif=True).first()
    president = None
    autres_membres = []
    
    if mandat_actif:
        # Récupération de tous les membres ordonnés
        membres_qs = BoardMembership.objects.filter(
            mandat=mandat_actif
        ).select_related('membership__user', 'role').order_by('role__ordre')
        
        # Isolation du président (premier rôle contenant "Président")
        president = membres_qs.filter(role__titre__icontains="Président").first()
        
        # Liste des autres membres (exclure le président s'il existe)
        if president:
            autres_membres = membres_qs.exclude(pk=president.pk)
        else:
            autres_membres = membres_qs
    
    return render(request, 'web_public/bureau/board_list.html', {
        'mandat': mandat_actif,
        'president': president,
        'autres_membres': autres_membres
    })

TYPE_RESSOURCE = 'RESSOURCE'
EPOQUE = timezone.make_aware(timezone.datetime(1970, 1, 1))   # date de repli pour trier un contenu sans date
TYPE_VIDEO = 'VIDEO'


def _carte_article(a):
    return {'titre': a.titre, 'date': a.date_publication, 'url': reverse('pub_article_detail', args=[a.slug]),
            'badge': a.get_type_display(), 'image': a.image, 'ressource': False,
            'a_la_une': a.a_la_une, 'nouveau': a.est_nouveau}


def _carte_video(v):
    return {'titre': v.libelle, 'date': v.ajoute_le, 'url': '', 'badge': 'Vidéo', 'image': None,
            'ressource': False, 'video': v, 'a_la_une': v.a_la_une, 'nouveau': v.est_nouveau}


def _carte_ressource(r):
    return {'titre': r.titre, 'date': r.cree_le, 'url': reverse('pub_ressource_detail', args=[r.pk]),
            'badge': r.get_categorie_display(), 'image': None, 'ressource': True,
            'a_la_une': False, 'nouveau': r.est_nouveau}


def ressource_detail(request, pk):
    """Page d'une ressource non réservée aux membres : description et bouton de téléchargement."""
    ressource = get_object_or_404(Resource.objects.visibles(), pk=pk, reserve_aux_membres=False)
    autres = Resource.objects.visibles().filter(reserve_aux_membres=False).exclude(pk=ressource.pk).order_by('-cree_le')[:3]
    return render(request, 'web_public/publications/ressource_detail.html', {
        'ressource': ressource,
        'autres_ressources': autres,
    })


def ressource_telecharger(request, pk):
    """Téléchargement public d'une ressource non réservée aux membres."""
    ressource = get_object_or_404(Resource.objects.visibles(), pk=pk, reserve_aux_membres=False)
    Resource.objects.filter(pk=ressource.pk).update(telechargements=F('telechargements') + 1)
    return FileResponse(ressource.fichier.open('rb'), as_attachment=True,
                        filename=ressource.fichier.name.split('/')[-1])


def publications(request):
    """Publications: opportunités ouvertes puis fil filtrable (articles, ressources libres et vidéos)."""
    tous = Article.objects.visibles().order_by('-date_publication')

    # Filtres: uniquement les types réellement publiés
    libelles = dict(Article.TYPE_CHOICES)
    comptes = tous.values('type').annotate(n=Count('id')).order_by('-n')
    types = [
        {
            'value': c['type'],
            'label': str(libelles.get(c['type'], c['type'].replace('_', ' ').capitalize())),
            'count': c['n'],
        }
        for c in comptes
    ]
    # Ressources non réservées et vidéos publiées: même famille, elles se mêlent au fil
    ressources = list(Resource.objects.visibles().filter(reserve_aux_membres=False))
    videos = list(Video.publiees())
    if ressources:
        types.append({'value': TYPE_RESSOURCE, 'label': 'Ressources', 'count': len(ressources)})
    if videos:
        types.append({'value': TYPE_VIDEO, 'label': 'Vidéos', 'count': len(videos)})
    type_actif = request.GET.get('type', '')
    if type_actif not in {t['value'] for t in types}:
        type_actif = ''

    a_la_une = None
    video_a_la_une = None
    if type_actif == TYPE_RESSOURCE:
        flux = [_carte_ressource(r) for r in ressources]
    elif type_actif == TYPE_VIDEO:
        flux = [_carte_video(v) for v in videos]
    else:
        articles = tous.filter(type=type_actif) if type_actif else tous
        # En tête (page 1) : le contenu « à la une » le plus récent, article ou vidéo ; sinon l'article le plus récent
        une_article = articles.filter(a_la_une=True).first()
        une_video = next((v for v in videos if v.a_la_une), None) if not type_actif else None
        if une_article and une_video:
            if une_article.date_publication and une_article.date_publication >= une_video.ajoute_le:
                une_video = None
            else:
                une_article = None
        if une_video:
            video_a_la_une = une_video
        else:
            a_la_une = une_article or articles.first()
        reste = articles.exclude(pk=a_la_une.pk) if a_la_une else articles
        flux = [_carte_article(a) for a in reste]
        if not type_actif:
            flux += [_carte_ressource(r) for r in ressources]
            flux += [_carte_video(v) for v in videos if v != video_a_la_une]
    # À la une d'abord, puis du plus récent au plus ancien
    flux.sort(key=lambda c: (c['a_la_une'], c['date'] or EPOQUE), reverse=True)
    page_obj = Paginator(flux, 9).get_page(request.GET.get('page'))

    opportunities = offres_ouvertes()

    return render(request, 'web_public/publications/publications.html', {
        'a_la_une': a_la_une if page_obj.number == 1 else None,
        'video_a_la_une': video_a_la_une if page_obj.number == 1 else None,
        'articles': page_obj,
        'types': types,
        'type_actif': type_actif,
        'total_articles': tous.count() + len(ressources) + len(videos),
        'opportunities': opportunities,
    })


def article_detail(request, slug):
    article = get_object_or_404(
        Article.objects.visibles().filter(Q(slug_fr=slug) | Q(slug_en=slug))
    )
    language = "en" if (
        article.titre_en and article.contenu_en and article.slug_en
        and slug == article.slug_en and slug != article.slug_fr
    ) else "fr"
    if slug == article.slug_en and language == "fr" and article.slug_fr:
        return redirect("pub_article_detail", slug=article.slug_fr, permanent=True)
    # Une lecture par session et par article: un rafraîchissement ne gonfle pas le compteur.
    if request.method == "GET":
        deja_lus = request.session.get("articles_lus", [])
        if article.pk not in deja_lus:
            Article.objects.filter(pk=article.pk).update(lectures=F("lectures") + 1)
            article.lectures += 1
            request.session["articles_lus"] = deja_lus + [article.pk]

    mots = len(strip_tags(article.contenu).split())
    related = (
        Article.objects.visibles()
        .exclude(pk=article.pk)
        .order_by('-date_publication')[:8]
    )

    request.LANGUAGE_CODE = language
    with translation.override(language):
        return render(request, 'web_public/publications/article_detail.html', {
            'article': article,
            'reading_minutes': max(1, round(mots / 200)),
            'related': related,
            'page_url': request.build_absolute_uri(),
            'seo_language': language,
            'seo_og_locale': 'en_US' if language == 'en' else 'fr_ML',
        })

def opportunity_detail(request, pk):
    # On vérifie que l'opportunité est bien publique
    opportunity = get_object_or_404(Opportunity.objects.visibles(), pk=pk, reserve_aux_membres=False)
    return render(request, 'web_public/publications/opportunity_detail.html', {'opp': opportunity})


def adhesion_info_view(request):
    # 1. On récupère le mandat actif via ton modèle Mandat
    mandat_actif = Mandat.objects.filter(actif=True).first()
    
    tresorier_nom = None
    tresorier_phone = None
    tresorier_phone_sec = None

    if mandat_actif:
        # 2. On cherche le membre du bureau avec le rôle Trésorier
        # Note : On utilise 'titre__icontains' pour être sûr de capter "Trésorier" ou "Trésorière"
        be_tresorier = BoardMembership.objects.filter(
            mandat=mandat_actif,
            role__titre__icontains="Trésorier"
        ).select_related('membership__user').first()

        if be_tresorier:
            user_obj = be_tresorier.membership.user
            tresorier_nom = f"{user_obj.first_name} {user_obj.last_name}"
            
            # 3. Récupération du téléphone sur ton modèle User
            # On vérifie d'abord 'phone', sinon 'secondary_phone'
            tresorier_phone = user_obj.phone or None
            tresorier_phone_sec = user_obj.secondary_phone or None

    context = {
        'frais_adhesion': parametres().frais_adhesion,
        'cotisation_annuelle': parametres().cotisation_annuelle,
        'total_a_regler': parametres().total_a_regler,
        'tresorier_nom': tresorier_nom,
        'tresorier_phone': tresorier_phone,
        'tresorier_phone_sec': tresorier_phone_sec,
        'mandat_nom': mandat_actif.nom if mandat_actif else "Mandat en cours"
    }
    return render(request, 'web_public/adhesion/adhesion_info.html', context)


def contact_view(request):
    """Formulaire de contact: validé côté serveur, protégé contre les robots, envoyé depuis
    l'adresse de l'association (le visiteur est en `reply_to`, jamais expéditeur)."""

    form = ContactForm()

    if request.method == "POST":
        form = ContactForm(request.POST)

        if form.is_valid():
            data = form.cleaned_data

            raison = antiabus.controler_formulaire(request, "contact", data["email"])
            if raison:
                # Réponse identique à un envoi normal, sans email.
                antiabus.journaliser_blocage(request, "contact", raison)
                messages.success(
                    request,
                    "Votre message a été transmis avec succès.",
                    extra_tags="contact",
                )
                return redirect("contact")

            antiabus.enregistrer_soumission(request, "contact", data["email"])

            params = parametres()
            destinataire = settings.CONTACT_EMAIL or params.email
            # Copies cachées réglées dans le backoffice (jamais le destinataire principal en double)
            copies = [a for a in params.contact_copies if a.lower() != destinataire.lower()]
            if not envoyer(
                TypeCourrier.CONTACT_SITE,
                destinataire,
                f"[Contact Site AMEE] {data['subject']}",
                f"De: {data['name']} <{data['email']}>\nObjet: {data['subject']}\n\nMessage:\n{data['message']}",
                reply_to=data["email"],
                bcc=copies,
            ):
                messages.error(request, "Votre message n'a pas pu être envoyé. Réessayez dans un instant ou écrivez-nous directement par email.")
                return render_contact(request, form)

            messages.success(
                request,
                "Votre message a été transmis avec succès.",
                extra_tags="contact",
            )
            return redirect("contact")

    return render_contact(request, form)


def render_contact(request, form):
    partenaires = Organization.objects.filter(est_actif=True)
    
    # FAQ: les tarifs viennent des paramètres de l'association
    params = parametres()
    faq_items = [
        {
            "q": "Quelles sont les conditions d'adhésion pour un consultant ?",
            "a": "Le réseau est réservé aux professionnels justifiant soit de 2 ans d'expérience spécifique en Évaluation Environnementale et Sociale (EES), soit de 5 ans d'expérience dans un domaine connexe."
        },
        {
            "q": "Quels sont les tarifs pour les membres individuels ?",
            "a": f"Les frais d'inscription s'élèvent à {fcfa(params.frais_adhesion)}, suivis d'une cotisation annuelle obligatoire de {fcfa(params.cotisation_annuelle)}."
        },
        {
            "q": "Un Bureau d'Étude peut-il intégrer le réseau ?",
            "a": f"Oui, les personnes morales peuvent devenir membres de l'AMEE moyennant une cotisation annuelle de {fcfa(params.cotisation_bureau_etude)}."
        },
        {
            "q": "Être membre donne-t-il accès au Roster des consultants ?",
            "a": "L'adhésion donne accès aux ressources internes et opportunités réservées. Cependant, l'inscription au Roster des consultants est un processus distinct soumis à la validation du Bureau, une fois l'adhésion et la cotisation enregistrées par la trésorerie."
        },
        {
            "q": "Comment les consultants sont-ils recommandés ?",
            "a": "Le Bureau peut marquer un profil déjà validé « Recommandé par l'AMEE » et retirer cette mention. Elle ne garantit ni mission ni contrat."
        },
        {
            "q": "Comment sont traités les incidents concernant un consultant ?",
            "a": "Un incident est examiné avant toute sanction. Selon les faits confirmés et l'historique, le Bureau peut décider d'une surveillance ou d'une suspension. Le consultant est informé et peut demander un réexamen."
        },
        {
            "q": "Où consulter les règles du roster ?",
            "a": "Le règlement du roster est disponible sur le site. Son acceptation est nécessaire pour déposer un dossier ; la date et la version acceptées sont enregistrées."
        }
    ]

    return render(request, 'web_public/contact.html', {
        'form': form,
        'antiabus_jeton': antiabus.jeton_formulaire(),
        'antiabus_piege': antiabus.PIEGE,
        'partenaires': partenaires,
        'faq_items': faq_items
    })

# ---------------------------------------------------------------------------
# Anciennes adresses du roster public
# ---------------------------------------------------------------------------

def _compte_actif(user):
    return user.is_authenticated and user.is_active and getattr(user, "is_active_account", True)


def roster_retire(request):
    """Les anciens liens de liste mènent à l'espace métier du pourvoyeur."""
    if _compte_actif(request.user) and request.user.role == "POURVOYEUR":
        return redirect("pourvoyeur_experts")
    return redirect("acceuil")


def roster_detail_retire(request, pk):
    """Conserve les anciens liens de fiche sans rétablir une page publique."""
    if _compte_actif(request.user) and request.user.role == "POURVOYEUR":
        return redirect("pourvoyeur_expert_detail", consultant_id=pk)
    return redirect("acceuil")



# ---------------------------------------------------------------------------
# Lettre d'information
# ---------------------------------------------------------------------------

def _retour_newsletter(request):
    retour = request.POST.get("retour", "")
    if retour and url_has_allowed_host_and_scheme(retour, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return retour
    return reverse("publications")


@require_POST
def newsletter_abonner(request):
    """Inscription à la lettre d'information. La réponse est toujours la même: rien n'indique si
    une adresse est déjà abonnée, ni si la soumission a été écartée par le contrôle anti-abus."""
    retour = _retour_newsletter(request)
    form = NewsletterForm(request.POST)

    if not form.is_valid():
        messages.error(request, "Indiquez une adresse email valide pour vous abonner.")
        return redirect(retour)

    email = form.cleaned_data["email"]
    raison = antiabus.controler_formulaire(request, "newsletter", email)
    if raison:
        antiabus.journaliser_blocage(request, "newsletter", raison)
    else:
        antiabus.enregistrer_soumission(request, "newsletter", email)
        abonne = newsletter.demander_abonnement(email, langue=getattr(request, "LANGUAGE_CODE", "fr")[:5])
        if abonne:
            newsletter.envoyer_confirmation(abonne)

    messages.success(
        request,
        "Si cette adresse est valide, un email de confirmation vient d'être envoyé. "
        "Cliquez sur le lien qu'il contient pour finaliser votre abonnement.",
    )
    return redirect(retour)


def newsletter_confirmer(request, jeton):
    abonne = newsletter.confirmer(jeton)
    return render(request, "web_public/newsletter/confirmation.html", {"abonne": abonne}, status=200 if abonne else 404)


@csrf_exempt  # le désabonnement en un clic des messageries envoie un POST sans jeton CSRF; le lien est secret
def newsletter_desabonner(request, jeton):
    """GET: page de confirmation (un lien dans un email ne doit rien modifier à lui seul).
    POST: désabonnement (aussi utilisé par le désabonnement en un clic des messageries)."""
    from web_public.models import AbonneNewsletter

    abonne = AbonneNewsletter.objects.filter(jeton=jeton).first()
    if abonne is None:
        return render(request, "web_public/newsletter/desabonnement.html", {"abonne": None}, status=404)

    if request.method == "POST":
        newsletter.desabonner(jeton)
        abonne.refresh_from_db()
        return render(request, "web_public/newsletter/desabonnement.html", {"abonne": abonne, "fait": True})

    return render(request, "web_public/newsletter/desabonnement.html", {"abonne": abonne, "fait": abonne.statut == "DESABONNE"})
