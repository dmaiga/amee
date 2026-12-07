# interactions/models.py
from django.db import models
from django.conf import settings
from django.db.models import Q


class ContactRequest(models.Model):

    STATUT_CHOICES = (
        ('ENVOYE', 'Demande envoyée'),
        ('MISSION_CONFIRME', 'Mission confirmée'),
        ('MISSION_TERMINEE', 'Mission terminée'),
        ('SANS_SUITE', 'Sans suite'),
        ('REFUSE', 'Refus du consultant'),
    )
    TYPE_INITIATIVE = (
        ("CONSULTANT", "Candidature consultant"),
        ("CLIENT", "Invitation client"),
    )
    
    initie_par = models.CharField(
        max_length=20,
        choices=TYPE_INITIATIVE
    )

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='demandes_clients'
    )

    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='demandes_consultant'
    )

    mission = models.ForeignKey(
        'missions.Mission',
        on_delete=models.CASCADE,
        related_name='contacts'
    )

    application = models.OneToOneField(
        "missions.MissionApplication", null=True, blank=True,
        on_delete=models.SET_NULL, related_name="contact_request",
    )

    message = models.TextField(blank=True, null=True)

    duree_estimee_jours = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    statut = models.CharField(
        max_length=30,
        choices=STATUT_CHOICES,
        default='ENVOYE'
    )

    date_derniere_relance = models.DateTimeField(
        null=True,
        blank=True
    )
    nb_relances = models.PositiveIntegerField(default=0)
    cree_le = models.DateTimeField(auto_now_add=True)

    date_suivi_prevu = models.DateTimeField(null=True, blank=True)
    suivi_envoye = models.BooleanField(default=False)

    suivi_effectue = models.BooleanField(default=False)
    date_suivi_reel = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.client} → {self.consultant} ({self.statut})"

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['mission', 'consultant'],
                name='unique_contact_per_mission_consultant'
            )
        ]
        
    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.statut in ('MISSION_CONFIRME', 'MISSION_TERMINEE'):
            from interactions.services import accorder_acces
            accorder_acces(self.mission.client, self.consultant, mission=self.mission)

    @property
    def est_collaboration_validee(self):
        return self.statut in ("MISSION_CONFIRME", "MISSION_TERMINEE")

    @property
    def etat_feedback(self):
    
        if self.statut != "MISSION_TERMINEE":
            return None
    
        if not hasattr(self, "feedback"):
            return "ATTENTE_FEEDBACK"
    
        if self.feedback.incident_signale:
            return "INCIDENT"
    
        return "OK"
    
    def terminer(self, par=None):
    
        if self.statut != "MISSION_CONFIRME":
            raise ValueError("Mission non active")
    
        from workflow.transitions import transition_status
        transition_status(self, "MISSION_TERMINEE", actor=par, reason="Clôture de mission")
        
        


class DemandeContact(models.Model):
    """Demande de mise en contact d'un pourvoyeur d'emploi auprès d'un consultant.

    Si le consultant accepte, le pourvoyeur accède à ses informations de contact et à son
    CV public, jusqu'à ce que le consultant retire l'accès. La demande n'est pas liée à
    une mission (la mission est facultative).

    Les deux sens existent: le demandeur (`pourvoyeur`) peut aussi être un consultant du
    roster qui s'adresse à un autre consultant (`consultant` désigne alors le destinataire).
    Entre consultants, l'acceptation crée une relation de réseau et ne donne accès à aucune
    coordonnée. Les noms de champs sont historiques et gardés tels quels.
    """

    STATUT_CHOICES = (
        ("EN_ATTENTE", "En attente"),
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
        ("RETIREE", "Accès retiré"),
    )

    pourvoyeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="demandes_contact_envoyees",
    )
    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="demandes_contact_recues",
    )
    mission = models.ForeignKey(
        "missions.Mission",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="demandes_contact",
    )
    message = models.TextField(blank=True, max_length=1000)
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="EN_ATTENTE")
    cree_le = models.DateTimeField(auto_now_add=True)
    repondu_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-cree_le"]
        constraints = [
            # Une seule demande vivante (en attente ou acceptée) par couple pourvoyeur / consultant.
            models.UniqueConstraint(
                fields=["pourvoyeur", "consultant"],
                condition=Q(statut__in=["EN_ATTENTE", "ACCEPTEE"]),
                name="unique_demande_contact_active",
            )
        ]

    def __str__(self):
        return f"{self.pourvoyeur} → {self.consultant} ({self.statut})"


class Blocage(models.Model):
    """Un utilisateur en bloque un autre: plus de demande dans aucun sens, plus visibles l'un pour l'autre.

    Distinct d'un signalement (qualité): le blocage est une décision personnelle, sans effet
    sur le compte de la personne bloquée et sans intervention du Bureau.
    """

    bloqueur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocages_emis"
    )
    bloque = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="blocages_recus"
    )
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]
        constraints = [
            models.UniqueConstraint(fields=["bloqueur", "bloque"], name="unique_blocage"),
            models.CheckConstraint(condition=~Q(bloqueur=models.F("bloque")), name="blocage_pas_soi_meme"),
        ]

    def __str__(self):
        return f"{self.bloqueur} bloque {self.bloque}"
