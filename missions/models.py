# missions/models.py

from django.db import models
from amee import uploads
from amee.fields import SecureFileField
from django.conf import settings
from django.utils import timezone
from django.db.models import Q
class MissionQuerySet(models.QuerySet):

    def visibles(self):
        today = timezone.now().date()

        return self.filter(
            type_publication="PUBLIQUE",
            statut__in=["ACTIVE","TERMINEE"]
        ).filter(
            Q(date_fin__gte=today) | Q(date_fin__isnull=True)
        ).order_by('-cree_le')

    def visibles_pour(self, consultant):
        """Missions publiques, plus les missions privées partagées nommément avec ce consultant."""
        today = timezone.now().date()
        partagees = self.filter(
            type_publication="PRIVEE",
            partages__consultant=consultant,
            statut__in=["ACTIVE", "TERMINEE"],
        ).filter(Q(date_fin__gte=today) | Q(date_fin__isnull=True))
        return self.filter(
            Q(pk__in=self.visibles().values("pk")) | Q(pk__in=partagees.values("pk"))
        ).order_by("-cree_le")


class Mission(models.Model):

    STATUT_CHOICES = (
    ("BROUILLON", "Brouillon"),
    ("ACTIVE", "Ouvert"),
    ("TERMINEE", "Clôturé"),
    ("ANNULEE", "Annulé"),
    )
    TYPE_PUBLICATION = (
        ("PUBLIQUE", "Appel à mission public : visible par tous les consultants"),
        ("PRIVEE", "Appel à mission privé : visible uniquement par les consultants que vous désignez"),
    )
    objects = MissionQuerySet.as_manager()
    
    type_publication = models.CharField(
        max_length=20,
        choices=TYPE_PUBLICATION,
        default="PUBLIQUE"
    )

    pourvoyeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="missions"
    )

    titre = models.CharField(max_length=255)

    description = models.TextField(
        help_text="Contexte général"
    )

    objectifs = models.TextField(blank=True)
    livrables_attendus = models.TextField(blank=True)

    domaine = models.CharField(max_length=255)

    NIVEAU_EXPERIENCE_CHOICES = (
        ("JUNIOR", "Junior"),
        ("CONFIRME", "Confirmé"),
        ("SENIOR", "Senior"),
        ("EXPERT", "Expert"),
    )
    niveau_experience_requis = models.CharField(
        max_length=20, choices=NIVEAU_EXPERIENCE_CHOICES, blank=True
    )

    MODE_TRAVAIL_CHOICES = (
        ("PRESENTIEL", "Présentiel"),
        ("DISTANCIEL", "Distanciel"),
        ("HYBRIDE", "Hybride"),
    )
    mode_travail = models.CharField(
        max_length=20, choices=MODE_TRAVAIL_CHOICES, blank=True
    )

    localisation = models.CharField(max_length=255, blank=True, null=True)

    duree_estimee_jours = models.PositiveIntegerField(null=True, blank=True)

    DEVISE_CHOICES = (
        ("XOF", "FCFA (XOF)"),
        ("EUR", "Euro (EUR)"),
        ("USD", "Dollar US (USD)"),
    )
    devise = models.CharField(max_length=3, choices=DEVISE_CHOICES, default="XOF", blank=True)

    budget_estime = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        null=True,
        blank=True
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default="ACTIVE"
    )
    date_fin = models.DateField(null=True, blank=True)
    
    cree_le = models.DateTimeField(auto_now_add=True)
    publie_le = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return self.titre
    from django.utils import timezone

    @property
    def est_visible(self):
        if self.type_publication != "PUBLIQUE":
            return False
        if self.statut != "ACTIVE":
            return False
        if not self.publie_le:
            return False
        if self.date_fin and self.date_fin < timezone.now().date():
            return False
        return True

class MissionPartage(models.Model):
    """Consultant désigné nommément par le pourvoyeur pour voir une mission privée."""

    mission = models.ForeignKey(Mission, on_delete=models.CASCADE, related_name="partages")
    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="missions_partagees"
    )
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le"]
        constraints = [
            models.UniqueConstraint(fields=["mission", "consultant"], name="unique_partage_mission_consultant"),
        ]

    def __str__(self):
        return f"{self.mission} → {self.consultant}"


class MissionDocument(models.Model):

    TYPE_DOC = (
        ("TOR", "Termes de référence"),
        ("CDC", "Cahier des charges"),
        ("ANNEXE", "Annexe technique"),
        ("AUTRE", "Autre"),
    )

    mission = models.ForeignKey(
        Mission,
        on_delete=models.CASCADE,
        related_name="documents"
    )

    type_document = models.CharField(
        max_length=20,
        choices=TYPE_DOC
    )

    fichier = SecureFileField(
        upload_to="missions/documents/",
        profile=uploads.OFFICE,
        private=True
    )

    nom = models.CharField(max_length=255)

    upload_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True
    )

    cree_le = models.DateTimeField(auto_now_add=True)

class MissionApplication(models.Model):
    STATUT_CHOICES = (
        ("EN_ATTENTE", "En attente"),
        ("RETENU", "Retenu"),
        ("REFUSE", "Refusé"),
        ("MISSION_CLOTUREE", "Appel clôturé sans décision"),
    )
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default="EN_ATTENTE"
    )
    mission = models.ForeignKey(
        Mission,
        related_name="applications",
        on_delete=models.CASCADE
    )
    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    message = models.TextField(blank=True)

    # dossier spécifique à cette mission
    proposition_technique = SecureFileField(
        profile=uploads.OFFICE,
        private=True,
        upload_to="applications/propositions/technique",
        null=True,
        blank=True
    )

    proposition_financiere = SecureFileField(
        profile=uploads.OFFICE,
        private=True,
        upload_to="applications/propositions/financiere",
        null=True,
        blank=True
    )
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("mission", "consultant")
