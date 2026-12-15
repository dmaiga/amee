from amee import uploads
from amee.fields import SecureFileField, SecureImageField
from amee.texte import adoucir_majuscules, normaliser_texte
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.utils.text import slugify

User = get_user_model()


JOURS_NOUVEAU = 14


def _est_recent(date):
    """Vrai si la date est dans les JOURS_NOUVEAU derniers jours (pour le badge « Nouveau »)."""
    return bool(date) and 0 <= (timezone.now() - date).days < JOURS_NOUVEAU


class SoftDeleteQuerySet(models.QuerySet):
    def delete(self):
        """Suppression douce: les lignes restent en base et peuvent être restaurées."""
        return self.update(supprime_le=timezone.now())

    def supprimes(self):
        return self.filter(supprime_le__isnull=False)

    def visibles(self):
        """Contenus visibles sur le site : publiés, et dont la date de publication (si elle existe) est passée."""
        visibles = self.filter(publie=True)
        if any(champ.name == "date_publication" for champ in self.model._meta.get_fields()):
            visibles = visibles.filter(models.Q(date_publication__isnull=True) | models.Q(date_publication__lte=timezone.now()))
        return visibles


class ActifManager(models.Manager.from_queryset(SoftDeleteQuerySet)):
    """Manager par défaut: ne voit que ce qui n'est pas dans la corbeille."""

    def get_queryset(self):
        return super().get_queryset().filter(supprime_le__isnull=True)


class SoftDeleteModel(models.Model):
    """Suppression douce: `objects` ignore la corbeille, `tous` la voit."""
    supprime_le = models.DateTimeField(null=True, blank=True, editable=False, db_index=True)
    supprime_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
        on_delete=models.SET_NULL, related_name="+",
    )

    objects = ActifManager()
    tous = models.Manager.from_queryset(SoftDeleteQuerySet)()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        # Texte « en gras » copié d'un réseau social (lettres mathématiques) : remis en lettres ordinaires.
        for champ in self._meta.concrete_fields:
            if isinstance(champ, (models.CharField, models.TextField)):
                valeur = getattr(self, champ.attname, None)
                if isinstance(valeur, str):
                    valeur = normaliser_texte(valeur)
                    if champ.attname in ("title", "titre") or champ.attname.startswith("titre_"):
                        valeur = adoucir_majuscules(valeur)  # titre tout en MAJUSCULES -> « Première lettre seulement »
                    setattr(self, champ.attname, valeur)
        super().save(*args, **kwargs)

    @property
    def est_supprime(self):
        return self.supprime_le is not None

    # État et audience, les mêmes mots sur toutes les familles de contenu
    BROUILLON, PROGRAMME, PUBLIE = "BROUILLON", "PROGRAMME", "PUBLIE"
    LIBELLES_ETAT = {"BROUILLON": "Brouillon", "PROGRAMME": "Programmé", "PUBLIE": "Publié"}
    LIBELLES_AUDIENCE = {"PUBLIC": "Public", "MEMBRES": "Membres"}

    @property
    def etat(self):
        """BROUILLON (non visible), PROGRAMME (date de publication à venir) ou PUBLIE."""
        if not getattr(self, "publie", True):
            return self.BROUILLON
        date = getattr(self, "date_publication", None)
        if date and date > timezone.now():
            return self.PROGRAMME
        return self.PUBLIE

    @property
    def etat_libelle(self):
        return self.LIBELLES_ETAT[self.etat]

    @property
    def audience(self):
        return "MEMBRES" if getattr(self, "reserve_aux_membres", False) else "PUBLIC"

    @property
    def audience_libelle(self):
        return self.LIBELLES_AUDIENCE[self.audience]

    def supprimer(self, par=None):
        self.supprime_le = timezone.now()
        self.supprime_par = par if getattr(par, "pk", None) else None
        type(self)._base_manager.filter(pk=self.pk).update(
            supprime_le=self.supprime_le, supprime_par=self.supprime_par
        )

    def restaurer(self):
        self.supprime_le = None
        self.supprime_par = None
        type(self)._base_manager.filter(pk=self.pk).update(supprime_le=None, supprime_par=None)

    def delete(self, using=None, keep_parents=False, definitif=False):
        if definitif:
            return super().delete(using=using, keep_parents=keep_parents)
        self.supprimer()


def generate_unique_slug(instance, title_field, slug_field):
    max_slug_length = instance._meta.get_field(slug_field).max_length or 255

    title = getattr(instance, title_field)
    if title and not getattr(instance, slug_field):

        base_slug = slugify(title)[:max_slug_length]
        slug = base_slug
        counter = 1

        ModelClass = instance.__class__

        filter_kwargs = {slug_field: slug}

        while ModelClass._base_manager.filter(**filter_kwargs).exclude(pk=instance.pk).exists():
            suffix = f"-{counter}"
            slug = f"{base_slug[:max_slug_length - len(suffix)]}{suffix}"
            filter_kwargs[slug_field] = slug
            counter += 1

        setattr(instance, slug_field, slug)

class Article(SoftDeleteModel):
    TYPE_CHOICES = (
        ("ACTUALITE", _("Actualité")),
        ("EVENEMENT", _("Événement")),
        ("COMMUNIQUE", _("Communiqué officiel")),
        ("OPPORTUNITE", _("Opportunité")),
        ("FORMATION", _("Formation / Atelier")),
        ("PARTENARIAT", _("Partenariat")),
        ("APPEL", _("Appel à participation")),
        ("WEBINAIRE", _("Webinaire")),
        ("CAMPAGNE", _("Campagne")),
        ("AUTRE", _("Autre")),
    )
    


    titre = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True, max_length=255)
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    contenu = models.TextField()
    image = SecureImageField(upload_to="cms/articles/", null=True, blank=True)
    lectures = models.PositiveIntegerField(default=0)    
    publie = models.BooleanField(default=False)
    a_la_une = models.BooleanField(
        default=False,
        verbose_name="À la une",
        help_text="Mis en avant en tête de la page d'accueil et des publications (le plus récent des articles à la une)",
    )
    
    newsletter_le = models.DateTimeField(
        null=True, blank=True, editable=False,
        help_text="Date à laquelle les abonnés de la lettre d'information en ont été informés (vide : pas encore).",
    )
    date_publication = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Laisser vide pour publier tout de suite ; une date à venir programme la publication"
    )
    
    lien_externe = models.CharField(
        blank=True,
        null=True,
        max_length=500,
        help_text="Lien externe (inscription, document officiel, partenaire...)"
    )
    
    publie_manuellement = models.BooleanField(
        default=False,
        help_text="Forcer la publication indépendamment de la date"
    )
    
    publie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )



    def save(self, *args, **kwargs):

        # ---------- GÉNÉRATION DES SLUGS ----------
        # On génère les slugs pour chaque langue définie dans modeltranslation
        generate_unique_slug(self, 'titre_fr', 'slug_fr')
        generate_unique_slug(self, 'titre_en', 'slug_en')

        # ---------- LOGIQUE PUBLICATION ----------
        # Publié sans date : visible tout de suite. Publié avec une date à venir : programmé.
        # Brouillon : jamais visible, quelle que soit la date.
        if self.publie and not self.date_publication:
            self.date_publication = timezone.now()

        super().save(*args, **kwargs)



    def __str__(self):
        return self.titre

    @property
    def est_nouveau(self):
        return self.publie and _est_recent(self.date_publication)

class ArticleDocument(models.Model):
    """Document joint à une actualité (PDF, Word, Excel, PowerPoint). Public comme l'article."""
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="documents")
    titre = models.CharField(max_length=255, blank=True, help_text="Laisser vide pour afficher le nom du fichier")
    fichier = SecureFileField(upload_to="cms/articles/documents/", profile=uploads.OFFICE)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le", "pk"]

    def __str__(self):
        return self.libelle

    @property
    def libelle(self):
        return self.titre or "Document"

    @property
    def extension(self):
        return self.fichier.name.rsplit(".", 1)[-1].upper() if "." in self.fichier.name else ""


class Opportunity(SoftDeleteModel):
    TYPE_CHOICES = (
        ("EMPLOI", "Offre d'emploi"),
        ("STAGE", "Stage"),
        ("APPEL_OFFRE", "Appel d'offre"),
        ("PARTENARIAT", "Collaboration"),
        ("AUTRE", "Autre"),
    )

    titre = models.CharField(max_length=255)
    description = models.TextField()
    type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    slug = models.SlugField(max_length=255, blank=True)
    date_limite = models.DateField(null=True, blank=True)
    reserve_aux_membres = models.BooleanField(default=True)
    fichier_joint = SecureFileField(upload_to="cms/opportunites/", profile=uploads.OFFICE, private=True, null=True, blank=True)
    publie = models.BooleanField(default=True)
    newsletter_le = models.DateTimeField(
        null=True, blank=True, editable=False,
        help_text="Date à laquelle les abonnés de la lettre d'information en ont été informés (vide : pas encore).",
    )
    date_publication = models.DateTimeField(
        null=True, blank=True,
        help_text="Laisser vide pour publier tout de suite ; une date à venir programme la publication",
    )
    lien_externe = models.CharField(
        blank=True,
        null=True,
        max_length=500,
        help_text="Lien externe"
    )
    cree_le = models.DateTimeField(auto_now_add=True)
    publie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )
    @property
    def est_expire(self):
        if not self.date_limite:
            return False
        return self.date_limite < timezone.now().date()

    @property
    def jours_restants(self):
        if not self.date_limite:
            return None
        return (self.date_limite - timezone.now().date()).days
    
    def save(self, *args, **kwargs):
        generate_unique_slug(self, 'titre_fr', 'slug_fr')
        generate_unique_slug(self, 'titre_en', 'slug_en')
        super().save(*args, **kwargs)

class Resource(SoftDeleteModel):
    CATEGORIE_CHOICES = (
        ("GUIDE", "Guide technique"),
        ("RAPPORT", "Rapport d'évaluation"),
        ("REGLEMENT", "Texte réglementaire"),
        ("ETUDE_CAS", "Étude de cas"),
        ("AUTRE", "Autre"),
    )
    titre = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    slug = models.SlugField(max_length=255, blank=True)
    fichier = SecureFileField(upload_to="cms/resources/", profile=uploads.OFFICE, private=True)
    categorie = models.CharField(max_length=30, choices=CATEGORIE_CHOICES)
    reserve_aux_membres = models.BooleanField(default=True)
    publie = models.BooleanField(default=True)
    date_publication = models.DateTimeField(
        null=True, blank=True,
        help_text="Laisser vide pour publier tout de suite ; une date à venir programme la publication",
    )
    telechargements = models.PositiveIntegerField(default=0)
    cree_le = models.DateTimeField(auto_now_add=True)
    publie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    def __str__(self):
        return f"[{self.get_categorie_display()}] {self.titre}"

    @property
    def est_nouveau(self):
        return self.publie and _est_recent(self.date_publication or self.cree_le)

    @property
    def extension(self):
        nom = self.fichier.name or ""
        return nom.rsplit(".", 1)[-1].upper() if "." in nom else ""

    @property
    def taille(self):
        """Taille du fichier en octets, ou None si le fichier est introuvable."""
        try:
            return self.fichier.size
        except (OSError, ValueError):
            return None
    
    def save(self, *args, **kwargs):
        generate_unique_slug(self, 'titre_fr', 'slug_fr')
        generate_unique_slug(self, 'titre_en', 'slug_en')
        super().save(*args, **kwargs)


class ResourceDocument(models.Model):
    """Document joint à une ressource (annexe, programme d'une salle…). Même accès que la ressource."""
    ressource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name="documents")
    titre = models.CharField(max_length=255, blank=True, help_text="Laisser vide pour afficher « Document »")
    fichier = SecureFileField(upload_to="cms/resources/documents/", profile=uploads.OFFICE, private=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le", "pk"]

    def __str__(self):
        return self.libelle

    @property
    def libelle(self):
        return self.titre or "Document"

    @property
    def extension(self):
        return self.fichier.name.rsplit(".", 1)[-1].upper() if "." in self.fichier.name else ""


class Mandat(models.Model):
    nom = models.CharField(max_length=100)
    date_debut = models.DateField()
    date_fin = models.DateField()
    actif = models.BooleanField(default=True)

    mot_president = models.TextField(
        blank=True,
        help_text="Message officiel du président pour ce mandat"
    )
    mot_president_approuve = models.BooleanField(default=False)
    mot_president_approuve_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="mots_president_approuves",
    )
    mot_president_approuve_le = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if self.actif:
            Mandat.objects.filter(actif=True).exclude(pk=self.pk).update(actif=False)
        if self.pk:
            precedent = Mandat.objects.filter(pk=self.pk).values(
                "mot_president", "mot_president_fr", "mot_president_en",
            ).first()
            if precedent and any(
                (getattr(self, champ) or "") != (precedent[champ] or "")
                for champ in ("mot_president", "mot_president_fr", "mot_president_en")
            ):
                self.mot_president_approuve = False
                self.mot_president_approuve_par = None
                self.mot_president_approuve_le = None
                if kwargs.get("update_fields") is not None:
                    kwargs["update_fields"] = set(kwargs["update_fields"]) | {
                        "mot_president_approuve", "mot_president_approuve_par", "mot_president_approuve_le",
                    }
        self.full_clean()
        super().save(*args, **kwargs)

    @classmethod
    def mandat_du_bureau(cls):
        """Le mandat dont les membres siègent au Bureau en ce moment.

        C'est le mandat actif, s'il a déjà ses membres. Sinon (nouveau mandat encore vide, ou ancien
        mandat clôturé sans suite), le dernier mandat qui a des membres: l'équipe sortante garde son
        accès au back-office tant que le nouveau Bureau n'est pas saisi, personne n'est enfermé dehors.
        La date de fin ne coupe rien: les mandats sont souvent reconduits, c'est la saisie du mandat suivant
        qui fait passer la main.
        """
        actif = cls.objects.filter(actif=True).first()
        if actif and BoardMembership.objects.filter(mandat=actif).exists():
            return actif
        return cls.objects.filter(boardmembership__isnull=False).order_by("-date_debut", "-pk").distinct().first()


class BoardRole(models.Model):
    titre = models.CharField(max_length=150, unique=True)
    ordre = models.PositiveIntegerField(default=0)
    actif = models.BooleanField(default=True)

    class Meta:
        ordering = ["ordre"]

    def __str__(self):
        return self.titre
    
class BoardMembership(models.Model):
    membership = models.ForeignKey("memberships.Membership", on_delete=models.CASCADE)
    mandat = models.ForeignKey(Mandat, on_delete=models.CASCADE)
    role = models.ForeignKey(BoardRole, on_delete=models.PROTECT)

    date_nomination = models.DateField(auto_now_add=True)

    class Meta:
        unique_together = ("mandat", "role")

class Gallery(SoftDeleteModel):
    title = models.CharField(max_length=200, verbose_name="Titre")
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    description = models.TextField(blank=True, verbose_name="Description")
    publie = models.BooleanField(default=False, verbose_name="Publiée")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_featured = models.BooleanField(
        default=False, 
        verbose_name="À la une",
        help_text="Affichée en premier sur l'accueil et dans la médiathèque (les autres albums y figurent aussi)"
    )
    cover_image = SecureImageField(
        upload_to='galleries/covers/', 
        blank=True, 
        null=True,
        verbose_name="Image de couverture",
        help_text="Image représentative de la galerie"
    )
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Créé par",
        related_name='created_galleries'
    )

    class Meta:
        verbose_name = "Galerie"
        verbose_name_plural = "Galeries"
        ordering = ['-created_at']
        permissions = [
            ("can_manage_all_galleries", "Peut gérer toutes les galeries"),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        # Garder des URL distinctes pour les versions française et anglaise.
        generate_unique_slug(self, 'title_fr', 'slug_fr')
        generate_unique_slug(self, 'title_en', 'slug_en')
        
        # Si nouvelle galerie et created_by non défini
        if not self.pk and not self.created_by and hasattr(self, 'request_user'):
            self.created_by = self.request_user
        
        super().save(*args, **kwargs)

    @property
    def video_couverture(self):
        """Vidéo choisie comme couverture (compatible avec prefetch_related('videos'))."""
        return next((v for v in self.videos.all() if v.est_couverture and v.publie), None)

    @property
    def photo_count(self):
        """Nombre de photos : valeur déjà calculée par la liste (`nb_photos`), sinon une requête."""
        nb = getattr(self, "nb_photos", None)
        return nb if nb is not None else self.photos.count()

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('public_gallery_detail', kwargs={'slug': self.slug})

class Photo(SoftDeleteModel):
    gallery = models.ForeignKey(
        Gallery, 
        on_delete=models.CASCADE, 
        related_name='photos',
        blank=True,
        null=True,
        verbose_name="Galerie associée"
    )
    title = models.CharField(
        max_length=200, 
        verbose_name="Titre",
        help_text="Titre descriptif de la photo"
    )
    image = SecureImageField(
        upload_to='galleries/photos/%Y/%m/%d/',
        verbose_name="Fichier image"
    )
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Uploadé par",
        related_name='uploaded_photos'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)
    is_standalone = models.BooleanField(
        default=False,
        verbose_name="Photo indépendante",
        help_text="Cocher si cette photo n'appartient à aucune galerie"
    )
    tags = models.ManyToManyField(
        'PhotoTag',
        blank=True,
        verbose_name="Mots-clés"
    )

    class Meta:
        verbose_name = "Photo"
        verbose_name_plural = "Photos"
        ordering = ['-uploaded_at']
        permissions = [
            ("can_manage_all_photos", "Peut gérer toutes les photos"),
        ]

    def __str__(self):
        return self.title or f"Photo #{self.id}"

    def save(self, *args, **kwargs):
        # Si nouvelle photo et uploaded_by non défini
        if not self.pk and not self.uploaded_by and hasattr(self, 'request_user'):
            self.uploaded_by = self.request_user
        
        # Vérification cohérence galerie/standalone
        if not self.gallery and not self.is_standalone:
            self.is_standalone = True
            
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('photo_detail', kwargs={'pk': self.pk})

class Video(SoftDeleteModel):
    """Vidéo publiée sur le site: un lien YouTube, Vimeo ou Google Drive, ou un fichier téléversé.

    Indépendante: le rattachement à une galerie est facultatif.
    """
    gallery = models.ForeignKey(
        Gallery, on_delete=models.SET_NULL, null=True, blank=True, related_name="videos",
        verbose_name="Galerie", help_text="Facultatif : range la vidéo dans une galerie",
    )
    titre = models.CharField(max_length=200, blank=True, verbose_name="Titre")
    description = models.TextField(blank=True, verbose_name="Description")
    publie = models.BooleanField(default=True, verbose_name="Publiée")
    lien = models.URLField(max_length=500, blank=True, verbose_name="Lien de la vidéo")
    fichier = SecureFileField(upload_to="galleries/videos/", profile=uploads.VIDEO, blank=True, verbose_name="Fichier vidéo")
    # Traitement d'un fichier téléversé: l'original attend dans une zone privée (source), puis la version
    # convertie est enregistrée dans `fichier` et l'original est supprimé.
    ATTENTE, EN_COURS, PRET, ECHEC = "ATTENTE", "EN_COURS", "PRET", "ECHEC"
    STATUTS_TRAITEMENT = (
        (ATTENTE, "En attente de traitement"),
        (EN_COURS, "Traitement en cours"),
        (PRET, "Prête"),
        (ECHEC, "Échec du traitement"),
    )
    source = SecureFileField(upload_to="videos/a_traiter/", profile=uploads.VIDEO, private=True, blank=True, editable=False)
    statut_traitement = models.CharField(max_length=10, choices=STATUTS_TRAITEMENT, default=PRET, editable=False, db_index=True)
    erreur_traitement = models.TextField(blank=True, editable=False)
    traitement_debut = models.DateTimeField(null=True, blank=True, editable=False)
    a_la_une = models.BooleanField(
        default=False, verbose_name="À la une",
        help_text="Mise en avant en tête de la médiathèque et de l'accueil",
    )
    est_couverture = models.BooleanField(
        default=False, verbose_name="Couverture de la galerie",
        help_text="Cette vidéo sert de couverture à la galerie (idéal : un clip de moins de 30 secondes)",
    )
    ajoute_le = models.DateTimeField(auto_now_add=True)
    ajoute_par = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        verbose_name = "Vidéo"
        verbose_name_plural = "Vidéos"
        ordering = ["ajoute_le", "pk"]

    def __str__(self):
        return self.libelle

    @property
    def libelle(self):
        return self.titre or "Vidéo"

    @property
    def est_nouveau(self):
        return self.publie and _est_recent(self.ajoute_le)

    @classmethod
    def publiees(cls):
        """Vidéos visibles sur le site: publiées, et dans une galerie publiée si elles y sont rangées."""
        return cls.objects.filter(publie=True).filter(
            models.Q(gallery__isnull=True) | models.Q(gallery__publie=True)
        ).exclude(lien="", fichier="").select_related("gallery").order_by("-a_la_une", "-ajoute_le", "-pk")

    @property
    def infos(self):
        """Fournisseur, adresse d'intégration et miniature d'un lien (None pour un fichier)."""
        from cms.videos import analyser

        if not self.lien:
            return None
        try:
            return analyser(self.lien)
        except ValueError:
            return None

    @property
    def est_fichier(self):
        return bool(self.fichier)

    @property
    def en_traitement(self):
        return self.statut_traitement in (self.ATTENTE, self.EN_COURS)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.est_couverture:
            # Une seule vidéo de couverture par galerie
            if self.gallery_id:
                Video._base_manager.filter(gallery_id=self.gallery_id).exclude(pk=self.pk).update(est_couverture=False)


class PhotoTag(models.Model):
    """Modèle pour les tags/catégories de photos"""
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Tag photo"
        verbose_name_plural = "Tags photos"
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
