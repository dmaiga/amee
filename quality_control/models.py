# quality_control/models.py
from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError
from missions.models import Mission
    
class IncidentReview(models.Model):

    contact_request = models.OneToOneField(
        "interactions.ContactRequest",
        on_delete=models.CASCADE
    )

    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    feedback = models.OneToOneField(
        "quality_control.Feedback",
        on_delete=models.CASCADE,
        related_name="incident"
    )


    cree_le = models.DateTimeField(auto_now_add=True)

    STATUTS = [
        ("OUVERT", "Ouvert"),
        ("ENQUETE", "Enquête en cours"),
        ("ANALYSE", "En analyse"),
        ("CLOTURE", "Clôturé"),
    ]

    statut = models.CharField(
        max_length=20,
        choices=STATUTS,
        default="OUVERT"
    )

    enqueteur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="incidents_assignes"
    )

    rapport_enquete = models.TextField(blank=True)
    decision = models.CharField(
        max_length=20,
        blank=True,
        null=True
    )

    date_cloture = models.DateTimeField(null=True, blank=True)


    from django.db import transaction
    
    @transaction.atomic
    def creer_signalement(self, niveau, commentaire, duree_mois=None):
        """Applique la sanction décidée à la clôture de l'incident.

        1: avertissement et mise sous surveillance (le consultant reste visible);
        2: suspension de 1 à 3 mois, avec date de fin;
        3: suspension jusqu'à l'examen par le Conseil (bannissement possible).
        Le niveau est calculé par `quality_control.sanctions.niveau_suivant` (compteur sur 12 mois).
        """
        from . import sanctions
        from .models import Signalement

        if self.statut == "CLOTURE":
            raise ValueError("Cet incident est déjà clôturé.")

        if hasattr(self, "signalement"):
            raise ValueError("Un signalement existe déjà pour cet incident.")

        if niveau not in (1, 2, 3):
            raise ValueError("Niveau de sanction inconnu.")

        if niveau == 2 and duree_mois not in (1, 2, 3):
            raise ValueError("Une suspension dure 1, 2 ou 3 mois.")

        signalement = Signalement.objects.create(
            incident=self,
            consultant=self.consultant,
            niveau=niveau,
            commentaire_interne=commentaire,
            duree_mois=duree_mois if niveau == 2 else None,
            conseil_requis=(niveau == 3),
        )
        sanctions.appliquer(signalement)

        from workflow.transitions import transition_status
        transition_status(self, "CLOTURE", reason="Incident traité avec sanction")

        return signalement

    @property
    def badge_class(self):
        return {
            "OUVERT": "badge-warning",
            "ENQUETE": "badge-info",
            "ANALYSE": "badge-primary",
            "CLOTURE": "badge-success",
        }.get(self.statut, "badge-ghost")

    @property
    def enqueteur_display(self):
        if not self.enqueteur:
            return "-"
    
        full = f"{self.enqueteur.first_name} {self.enqueteur.last_name}".strip()
        return full if full else self.enqueteur.email
    
class ConsultantFeedback(models.Model):

    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    pourvoyeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pourvoyeur_feedbacks"
    )

    mission = models.ForeignKey(
        Mission,
        on_delete=models.CASCADE
    )

    note = models.PositiveIntegerField()

    commentaire = models.TextField(blank=True)

    incident_signale = models.BooleanField(default=False)

    cree_le = models.DateTimeField(auto_now_add=True)

class Feedback(models.Model):

    contact_request = models.OneToOneField(
        "interactions.ContactRequest",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="feedback"
    )

    application = models.OneToOneField(
        "missions.MissionApplication",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="feedback"
    )

    pourvoyeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    note = models.PositiveIntegerField()
    commentaire = models.TextField(blank=True)

    incident_signale = models.BooleanField(default=False)
    description_incident = models.TextField(blank=True)

    cree_le = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback {self.note}/5"
  
    @property
    def mission(self):
        if self.contact_request:
            return self.contact_request.mission
        if self.application:
            return self.application.mission

    @property
    def consultant(self):
        if self.contact_request:
            return self.contact_request.consultant
        if self.application:
            return self.application.consultant

    def save(self, *args, **kwargs):

        is_new = self.pk is None

        # cas mission ciblée
        if self.contact_request:

            if self.contact_request.pourvoyeur != self.pourvoyeur:
                raise ValidationError(
                    "Ce pourvoyeur ne correspond pas à la mission."
                )

            if self.contact_request.statut != "MISSION_TERMINEE":
                raise ValidationError(
                    "Feedback autorisé uniquement après mission terminée."
                )

        # cas mission publique
        elif self.application:

            if self.application.mission.pourvoyeur != self.pourvoyeur:
                raise ValidationError(
                    "Ce pourvoyeur ne correspond pas à la mission."
                )

        else:
            raise ValidationError(
                "Le feedback doit être lié à une collaboration."
            )

        super().save(*args, **kwargs)

        # créer incident seulement à la création
        if is_new and self.incident_signale:

            IncidentReview.objects.get_or_create(
                contact_request=self.contact_request,
                consultant=(
                    self.contact_request.consultant
                    if self.contact_request
                    else self.application.consultant
                ),
                feedback=self
            )

class Signalement(models.Model):

    incident = models.OneToOneField(
        "IncidentReview",
        on_delete=models.CASCADE,
        related_name="signalement"
    )

    consultant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    niveau = models.PositiveSmallIntegerField(
        choices=(
            (1, "Premier avertissement"),
            (2, "Suspension"),
            (3, "Examen conseil"),
        )
    )

    commentaire_interne = models.TextField()
    cree_le = models.DateTimeField(auto_now_add=True)

    # --- Suspension (niveau 2): durée de 1 à 3 mois, avec date de fin et levée ---
    duree_mois = models.PositiveSmallIntegerField(null=True, blank=True)
    date_debut = models.DateTimeField(null=True, blank=True)
    date_fin = models.DateTimeField(null=True, blank=True)
    levee_le = models.DateTimeField(null=True, blank=True)

    # --- Médiation et formation (niveau 1): se déroulent hors du système, on garde la trace ---
    mediation_le = models.DateField(null=True, blank=True)
    mediation_commentaire = models.TextField(blank=True)

    # --- Examen par le Conseil (niveau 3): décision hors système, on garde la trace ---
    DECISIONS_CONSEIL = (
        ("BANNISSEMENT", "Bannissement du Roster"),
        ("REINTEGRATION", "Pas de bannissement: retour sous surveillance"),
    )
    conseil_requis = models.BooleanField(default=False)
    decision_conseil = models.CharField(max_length=20, choices=DECISIONS_CONSEIL, blank=True)
    date_conseil = models.DateField(null=True, blank=True)
    commentaire_conseil = models.TextField(blank=True)

    @property
    def en_cours(self):
        """Sanction qui produit encore un effet sur le consultant."""
        if self.niveau == 2:
            return self.levee_le is None
        if self.niveau == 3:
            return not self.decision_conseil
        return self.niveau == 1

    def save(self, *args, **kwargs):
        if not self.incident_id:
            raise ValueError("Un signalement doit provenir d'un incident.")
        super().save(*args, **kwargs)
