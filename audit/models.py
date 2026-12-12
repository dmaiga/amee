from django.conf import settings
from django.db import models
from django.utils import timezone


class AuditEvent(models.Model):
    """Journal append-only des actions sensibles, y compris sur les objets supprimés."""

    DOMAINE_CHOICES = (
        ("TRESORERIE", "Trésorerie"),
        ("ADHESION", "Adhésion"),
        ("ROSTER", "Roster consultant"),
        ("GESTION", "Groupe de gestion"),
    )

    domaine = models.CharField(max_length=16, choices=DOMAINE_CHOICES)
    action = models.CharField(max_length=48)
    objet_type = models.CharField(max_length=100)
    objet_id = models.CharField(max_length=64)
    instantane = models.JSONField(default=dict)
    details = models.JSONField(default=dict, blank=True)
    motif = models.TextField(blank=True)
    acteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="evenements_audit",
    )
    cree_le = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ("-cree_le", "-pk")
        indexes = [
            models.Index(fields=("domaine", "cree_le"), name="audit_domain_date_idx"),
            models.Index(fields=("objet_type", "objet_id"), name="audit_object_idx"),
        ]
        permissions = [("view_financial_audit", "Peut consulter l’audit financier")]

    def __str__(self):
        return f"{self.get_domaine_display()} · {self.action} · {self.objet_type} #{self.objet_id}"
