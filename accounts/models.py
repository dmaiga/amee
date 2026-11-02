# accounts/models.py
from django.db import models
from amee.fields import SecureImageField
from django.contrib.auth.models import AbstractUser, BaseUserManager
import uuid
from quality_control.models import Feedback
    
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
        ('CLIENT', 'Institution / Recruteur'),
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
        default='CLIENT'
    )

    is_active_account = models.BooleanField(default=True)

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

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.email} - {self.get_role_display()}"

    @property
    def est_recommande_amee(self):
    
        if self.role != "CONSULTANT":
            return False
    
        feedbacks = Feedback.objects.filter(
            contact_request__consultant=self,
            note__gte=4
        )
    
        return feedbacks.count() >= 5

    @property
    def est_membre_bureau_actif(self):
        from cms.models import Mandat, BoardMembership
    
        mandat_actif = Mandat.objects.filter(actif=True).first()
    
        if not mandat_actif:
            return False
    
        return BoardMembership.objects.filter(
            mandat=mandat_actif,
            membership__user=self
        ).exists()
