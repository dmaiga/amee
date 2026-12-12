# accounts/models.py
from django.conf import settings
from django.db import models
from amee.fields import SecureImageField
from django.contrib.auth.models import AbstractUser, BaseUserManager
import uuid
from django.utils.text import slugify
import os

from django.utils import timezone




def member_avatar_path(instance, filename):
    ext = filename.split(".")[-1]
    filename = f"{slugify(instance.email)}_{uuid.uuid4().hex[:8]}.{ext}"
    return os.path.join("avatars/members/", filename)
# =====================================================
# Custom User Manager (LOGIN PAR EMAIL)
# =====================================================

class UserManager(BaseUserManager):

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Un email est obligatoire.")

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)

        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("role", "SUPERADMIN")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


# =====================================================
# Custom User Model
# =====================================================

class User(AbstractUser):


    ROLE_CHOICES = (
        
        ('SUPERADMIN', 'Administrateur Système'),
        ('BUREAU', 'Membre du Bureau / Conseil'),
        ('COMPTA', 'Comptabilité'),

       
        ('MEMBER', 'Membre Adhérent'),
        ('CONSULTANT', 'Expert Roster'),
        ('POURVOYEUR', "Pourvoyeur d'emploi"),
        ('VISITEUR', 'Visiteur'),
    )

    STATUT_QUALITE = (
        ("NORMAL", "Normal"),
        ("SURVEILLANCE", "Sous surveillance"),
        ("SUSPENDU", "Suspendu"),
        ("BANNI", "Banni"),
    )
    
    statut_qualite = models.CharField(
        max_length=20,
        choices=STATUT_QUALITE,
        default="NORMAL"
    )
    
    # username conservé mais auto-généré
    username = models.CharField(
        max_length=150,
        unique=True,
        blank=True
    )

    email = models.EmailField(unique=True, max_length=255)
    phone = models.CharField(max_length=30, blank=True)
    id_membre_association = models.CharField(
        max_length=50,
        unique=True,
        null=True,
        blank=True
    )
    
    organization = models.ForeignKey(
        "organizations.Organization",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="membres"
    )

    photo = SecureImageField(
        private=True,
        max_side=800,
        upload_to=member_avatar_path,
        null=True,
        blank=True
    )
    photo_miniature = SecureImageField(
        private=True,
        upload_to="avatars/members/miniatures/",
        null=True,
        blank=True,
        editable=False,
    )

    secondary_phone = models.CharField(max_length=30, blank=True)
    nationalite = models.CharField(max_length=255, blank=True)
    pays_residence = models.CharField(max_length=255, blank=True)
     
    external_id = models.UUIDField(
        default=uuid.uuid4,
        editable=False,
        unique=True
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='POURVOYEUR'
    )

    is_active_account = models.BooleanField(default=True)

    # Inscription: l'adresse email est confirmée par un lien à usage unique, et l'utilisateur
    # accepte le traitement de ses données (case horodatée) dès le formulaire public.
    email_confirme_le = models.DateTimeField(null=True, blank=True)
    # Visibilité dans le réseau (lot 22) : la règle est « visible par défaut », la personne peut passer en privé.
    profil_prive = models.BooleanField(default=False)
    consentement_reseau_le = models.DateTimeField(null=True, blank=True)

    # LOGIN PAR EMAIL
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    objects = UserManager()

    # ============================
    # AUTO USERNAME GENERATION
    # ============================
    def generate_username(self):
        base_username = slugify(f"{self.first_name}{self.last_name}") or "user"
        username = base_username
        counter = 1

        while User.objects.filter(username=username).exclude(pk=self.pk).exists():
            username = f"{base_username}{counter}"
            counter += 1

        return username

    def activer_membre(self):
        """
        Transforme un utilisateur en membre officiel AMEE
        """
        if not self.id_membre_association:

            year = timezone.now().year

            last = User.objects.filter(
                id_membre_association__startswith=f"MEM-{year}-"
            ).order_by("-id_membre_association").first()

            if not last or not last.id_membre_association:
                num = 1
            else:
                num = int(last.id_membre_association.split("-")[-1]) + 1

            self.id_membre_association = f"MEM-{year}-{num:03d}"

        self.role = "MEMBER"
        self.save(update_fields=["id_membre_association", "role"])
        
    def save(self, *args, **kwargs):
        # Génère username seulement s'il est vide
        if not self.username:
            self.username = self.generate_username()

        photo_avant = None
        if self.pk:
            photo_avant = type(self).objects.filter(pk=self.pk).values_list("photo", flat=True).first()

        super().save(*args, **kwargs)

        from amee import uploads

        if uploads.maj_miniature(self, "photo", "photo_miniature", photo_avant):
            super().save(update_fields=["photo_miniature"])

    def __str__(self):
        return f"{self.email} - {self.get_role_display()}"

    @property
    def etape_inscription(self):
        """Où en est un candidat à l'adhésion: EMAIL_A_CONFIRMER, DOSSIER_A_COMPLETER,
        puis le statut de son adhésion (EN_ATTENTE, VALIDE, REFUSE)."""
        if not self.email_confirme_le:
            return "EMAIL_A_CONFIRMER"
        membership = getattr(self, "membership", None)
        if membership is None:
            return "DOSSIER_A_COMPLETER"
        return membership.statut

    @property
    def donnees_acceptees_le(self):
        """Date d'acceptation du traitement des données (dernier consentement de la table `Consentement`)."""
        if not self.pk:
            return None
        c = self.consentements.filter(type="DONNEES").order_by("-accepte_le", "-pk").first()
        return c.accepte_le if c else None

    @property
    def est_membre_bureau_actif(self):
        from cms.models import Mandat, BoardMembership

        mandat_actif = Mandat.mandat_du_bureau()

        if not mandat_actif:
            return False

        adhesion = getattr(self, "membership", None)
        if not adhesion or not adhesion.est_membre_actif:
            return False

        return BoardMembership.objects.filter(
            mandat=mandat_actif,
            membership=adhesion,
        ).exists()



class Tentative(models.Model):
    """Journal minimal pour limiter les abus (inscriptions, connexions, formulaires).

    Aucune donnée en clair: l'adresse IP et l'email sont conservés sous forme d'empreinte.
    Les lignes sont purgées par `purger_inscriptions`.
    """

    KIND_CHOICES = (
        ("inscription", "Inscription"),
        ("connexion", "Échec de connexion"),
        ("renvoi", "Renvoi de confirmation"),
        ("contact", "Formulaire de contact"),
        ("newsletter", "Abonnement à la newsletter"),
        ("reinitialisation", "Demande de réinitialisation du mot de passe"),
    )

    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    cle = models.CharField(max_length=64, db_index=True)
    cree_le = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["kind", "cle", "cree_le"])]


class AccesGestion(models.Model):
    """Accès à la gestion (backoffice), distinct de l'identité (`User.role`) et du mandat du Bureau.

    Une personne du groupe garde son identité de consultant ou de membre ; seul ce rôle décide de ce qu'elle
    peut gérer. Révoquer = `actif=False` (la ligne reste, pour la trace et pour ne pas être recréée).
    """

    ROLES = (
        ("SUPERADMIN", "Administrateur système"),
        ("BUREAU", "Bureau"),
        ("COMPTA", "Comptabilité"),
    )
    DESCRIPTIONS = {
        "SUPERADMIN": "Gère les comptes, les rôles et l'accès technique. Consulte l'audit.",
        "BUREAU": "Décide des adhésions et du roster, publie les contenus.",
        "COMPTA": "Enregistre et vérifie les paiements et cotisations.",
    }

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="acces_gestion")
    role = models.CharField(max_length=12, choices=ROLES)
    actif = models.BooleanField(default=True)
    cree_le = models.DateTimeField(auto_now_add=True)
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "accès à la gestion"
        verbose_name_plural = "accès à la gestion"

    def __str__(self):
        return f"{self.user} : {self.get_role_display()}{'' if self.actif else ' (retiré)'}"

    @property
    def description(self):
        return self.DESCRIPTIONS.get(self.role, "")


class Consentement(models.Model):
    """Consentement horodaté et versionné d'une personne (historique conservé)."""

    DONNEES = "DONNEES"
    RESEAU = "RESEAU"
    REGLEMENT_ROSTER = "REGLEMENT_ROSTER"
    TYPES = (
        (DONNEES, "Traitement des données"),
        (RESEAU, "Règle du réseau (identité visible des membres)"),
        (REGLEMENT_ROSTER, "Règlement du roster"),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="consentements")
    type = models.CharField(max_length=20, choices=TYPES)
    version = models.CharField(max_length=40, blank=True)
    accepte_le = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-accepte_le", "-pk"]
        indexes = [models.Index(fields=["user", "type"], name="consent_user_type_idx")]

    def __str__(self):
        return f"{self.user} : {self.get_type_display()} ({self.accepte_le:%d/%m/%Y})"
