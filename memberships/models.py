# memberships/models.py

from django.db import models
from amee import uploads
from amee.fields import SecureFileField
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
    
from django.utils.text import slugify
import os


def member_avatar_path(instance, filename):
    ext = filename.split(".")[-1]
    filename = f"{slugify(instance.user.email)}.{ext}"
    return os.path.join("avatars/members/", filename)


User = get_user_model()

from django.utils import timezone

class Membership(models.Model):

    ELIGIBILITE = (
        ("OPTION1", "Env/Social + 2 ans"),
        ("OPTION2", "Autre domaine + 5 ans"),
    )

    STATUT = (
        ("EN_ATTENTE", "En attente"),
        ("VALIDE", "Validé"),
        ("REFUSE", "Refusé"),
    )

    DIPLOME_NIVEAU = (
        ("LICENCE", "Licence"),
        ("MASTER", "Master"),
        ("DOCTORAT", "Doctorat"),
        ("AUTRE", "Autre"),
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="membership"
    )

    # ===== ELIGIBILITE =====
    eligibilite_option = models.CharField(max_length=20, choices=ELIGIBILITE)

    cv_document = SecureFileField(
        profile=uploads.DOCUMENT,
        private=True,
        upload_to="adhesion/cv/",
        null=True,
        blank=True
    )

    diplome_niveau = models.CharField(
        max_length=20,
        choices=DIPLOME_NIVEAU,
        null=True,
        blank=True
    )

    diplome_intitule = models.CharField(
        max_length=255,
        blank=True
    )
    
    annee_diplome = models.CharField(
        max_length=255,
        blank=True
    )

    diplome_document = SecureFileField(
        profile=uploads.DOCUMENT,
        private=True,
        upload_to="adhesion/diplomes/",
        null=True,
        blank=True
    )
    
    # décision bureau
    
    statut = models.CharField(
        max_length=20,
        choices=STATUT,
        default="EN_ATTENTE"
    )

    valide_par = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="adhesions_validation"
    )
    motif_refus = models.TextField(blank=True)
    date_activation = models.DateField(null=True, blank=True)
    date_expiration = models.DateField(null=True, blank=True)

    cree_le = models.DateTimeField(auto_now_add=True)

    # ===============================
    # SOURCE DE VÉRITÉ
    # ===============================
    @property
    def est_actif(self):
        """Accès dérivé des périodes dès qu’elles existent; repli temporaire sur les anciennes dates."""
        if self.statut != "VALIDE":
            return False
        aujourd_hui = timezone.now().date()
        periodes = self.periodes.all()
        if periodes.exists():
            return periodes.filter(
                statut="VALIDE",
                date_debut__lte=aujourd_hui,
                date_fin__gte=aujourd_hui,
            ).exists()
        return self.date_expiration is not None and self.date_expiration >= aujourd_hui
  
    @property
    def est_membre_actif(self):
        return self.est_actif
  
    from datetime import date
    
    @property
    def jours_restants(self):
        if not self.date_expiration:
            return None
    
        delta = self.date_expiration - timezone.now().date()
        return delta.days

    def __str__(self):
        return f"{self.user.email} - actif:{self.est_actif}"

    @property
    def dernier_validateur(self):
    
        transaction = self.user.transactions.filter(
            statut="VALIDEE",
            categorie="COTISATION"
        ).order_by("-date_transaction").first()
    
        return transaction.cree_par if transaction else None


class MembershipPeriod(models.Model):
    STATUT_CHOICES = (
        ("VALIDE", "Période valide"),
        ("ANNULEE", "Période clôturée après suppression d’une écriture"),
        ("CORRIGEE", "Période remplacée par correction"),
    )
    ORIGINE_CHOICES = (
        ("PAIEMENT", "Émise par une cotisation"),
        ("REPRISE", "Reprise des dates existantes"),
        ("CORRECTION", "Correction manuelle auditée"),
    )

    membership = models.ForeignKey(Membership, on_delete=models.PROTECT, related_name="periodes")
    date_debut = models.DateField()
    date_fin = models.DateField()
    statut = models.CharField(max_length=12, choices=STATUT_CHOICES, default="VALIDE")
    origine = models.CharField(max_length=12, choices=ORIGINE_CHOICES, default="PAIEMENT")
    source_transaction = models.OneToOneField(
        "tresorerie.Transaction", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="periode_adhesion_emise",
    )
    cree_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="periodes_adhesion_creees",
    )
    motif_correction = models.TextField(blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("date_debut", "pk")
        indexes = [models.Index(fields=("membership", "statut", "date_debut", "date_fin"), name="membership_period_idx")]

    def clean(self):
        super().clean()
        erreurs = {}
        if self.date_fin < self.date_debut:
            erreurs["date_fin"] = "La fin de période ne peut pas précéder son début."
        if self.statut == "CORRIGEE" and not self.motif_correction.strip():
            erreurs["motif_correction"] = "Une période remplacée doit être motivée."
        if self.source_transaction_id and self.membership_id:
            transaction = self.source_transaction
            if transaction.categorie != "COTISATION" or transaction.membre_id != self.membership.user_id:
                erreurs["source_transaction"] = "La transaction doit être une cotisation du membre concerné."
        if self.statut == "VALIDE" and self.membership_id and self.date_debut and self.date_fin:
            chevauchement = type(self).objects.filter(
                membership_id=self.membership_id,
                statut="VALIDE",
                date_debut__lte=self.date_fin,
                date_fin__gte=self.date_debut,
            )
            if self.pk:
                chevauchement = chevauchement.exclude(pk=self.pk)
            if chevauchement.exists():
                erreurs["date_debut"] = "Cette période chevauche déjà une autre période valide."
        if erreurs:
            raise ValidationError(erreurs)

    def __str__(self):
        return f"{self.membership.user} : {self.date_debut} – {self.date_fin}"

