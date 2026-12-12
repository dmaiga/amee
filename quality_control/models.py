# quality_control/models.py
from django.db import models, transaction
from django.conf import settings
from django.core.exceptions import ValidationError
from missions.models import Mission
    
class IncidentReview(models.Model):

    contact_request = models.ForeignKey(
        "interactions.ContactRequest",
        on_delete=models.CASCADE,
        related_name="incidents",
    )

    # Personne visée par le signalement: un consultant ou un pourvoyeur.
    cible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    signalement = models.OneToOneField(
        "quality_control.Signalement",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="incident",
    )

    # Ancien mode de déclaration (case « incident » du feedback), conservé pour l'historique.
    feedback = models.OneToOneField(
        "quality_control.Feedback",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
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


    @transaction.atomic
    def creer_sanction(self, niveau, commentaire, duree_mois=None, acteur=None):
        """Applique la sanction décidée à la clôture de l'incident.

        1: avertissement et mise sous surveillance (le compte reste visible);
        2: suspension de 1 à 3 mois, avec date de fin;
        3: suspension jusqu'à l'examen par le Conseil (bannissement possible).
        Le niveau est calculé par `quality_control.sanctions.niveau_suivant` (compteur sur 12 mois).
        """
        from . import sanctions

        if self.statut == "CLOTURE":
            raise ValueError("Cet incident est déjà clôturé.")

        if hasattr(self, "sanction"):
            raise ValueError("Une sanction existe déjà pour cet incident.")

        if niveau not in (1, 2, 3):
            raise ValueError("Niveau de sanction inconnu.")

        if niveau == 2 and duree_mois not in (1, 2, 3):
            raise ValueError("Une suspension dure 1, 2 ou 3 mois.")

        sanction = Sanction.objects.create(
            incident=self,
            cible=self.cible,
            niveau=niveau,
            commentaire_interne=commentaire,
            duree_mois=duree_mois if niveau == 2 else None,
            conseil_requis=(niveau == 3),
        )
        sanctions.appliquer(sanction)
        self.journaliser(acteur, "SANCTION", f"Niveau {niveau}" + (f", {duree_mois} mois" if niveau == 2 else ""))

        from workflow.transitions import transition_status
        transition_status(self, "CLOTURE", actor=acteur, reason="Incident traité avec sanction")

        return sanction

    def journaliser(self, acteur, action, detail=""):
        """Trace d'une action du Bureau (ou du système, `acteur=None`) sur cet incident."""
        return JournalIncident.objects.create(incident=self, acteur=acteur, action=action, detail=detail)

    @property
    def badge_ds(self):
        """Classe de badge du système des espaces connectés."""
        return {
            "OUVERT": "badge--warning", "ENQUETE": "badge--info", "ANALYSE": "badge--info", "CLOTURE": "badge--success",
        }.get(self.statut, "badge--neutral")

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
    def incident_declare(self):
        """Le pourvoyeur a déclaré un incident sur cette collaboration (ancienne case ou signalement)."""
        if self.incident_signale:
            return True
        return bool(self.contact_request_id) and self.contact_request.signalements.filter(auteur=self.pourvoyeur).exists()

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

class Sanction(models.Model):
    """Sanction appliquée à un consultant ou à un pourvoyeur après un incident confirmé."""

    incident = models.OneToOneField(
        "IncidentReview",
        on_delete=models.CASCADE,
        related_name="sanction"
    )

    cible = models.ForeignKey(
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
        """Sanction qui produit encore un effet sur la personne sanctionnée."""
        if self.niveau == 2:
            return self.levee_le is None
        if self.niveau == 3:
            return not self.decision_conseil
        return self.niveau == 1

    def save(self, *args, **kwargs):
        if not self.incident_id:
            raise ValueError("Une sanction doit provenir d'un incident.")
        super().save(*args, **kwargs)


class Signalement(models.Model):
    """Déclaration d'un problème survenu pendant une collaboration, faite par le pourvoyeur ou le consultant.

    Elle ouvre un incident (`IncidentReview`) que le Bureau instruit. La personne visée n'en voit
    ni le contenu ni l'auteur; elle n'est informée que d'une éventuelle sanction.
    """

    CATEGORIES = (
        ("COMPORTEMENT", "Comportement ou manque de respect"),
        ("TRAVAIL", "Travail non réalisé ou de qualité insuffisante"),
        ("ENGAGEMENT", "Engagement non tenu (délais, paiement, conditions)"),
        ("CONFORMITE", "Sécurité, éthique ou conformité"),
        ("AUTRE", "Autre"),
    )

    contact_request = models.ForeignKey(
        "interactions.ContactRequest", on_delete=models.CASCADE, related_name="signalements"
    )
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="signalements_faits"
    )
    cible = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="signalements_recus"
    )
    categorie = models.CharField(max_length=20, choices=CATEGORIES)
    description = models.TextField(max_length=3000)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-cree_le"]
        constraints = [
            models.CheckConstraint(condition=~models.Q(auteur=models.F("cible")), name="signalement_auteur_different_cible"),
        ]

    def __str__(self):
        return f"Signalement #{self.pk}"

    @property
    def mission(self):
        return self.contact_request.mission


class JournalIncident(models.Model):
    """Trace de qui a fait quoi, et quand, sur un incident (jamais modifiée ni effacée)."""

    ACTIONS = (
        ("RECEPTION", "Signalement reçu"),
        ("AFFECTATION", "Enquêteur affecté"),
        ("ANALYSE", "Passé en analyse"),
        ("CLOTURE_SANS_SUITE", "Clôturé sans suite"),
        ("SANCTION", "Sanction appliquée"),
        ("MEDIATION", "Médiation enregistrée"),
        ("SUSPENSION_LEVEE", "Suspension levée"),
        ("DECISION_CONSEIL", "Décision du Conseil enregistrée"),
    )

    incident = models.ForeignKey(IncidentReview, on_delete=models.CASCADE, related_name="journal")
    acteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="actions_incidents"
    )
    action = models.CharField(max_length=30, choices=ACTIONS)
    detail = models.TextField(blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le", "pk"]

    def __str__(self):
        return f"{self.get_action_display()} (incident {self.incident_id})"
