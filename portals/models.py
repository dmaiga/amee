# portals/models.py

from django.db import models
from amee.fields import SecureImageField
from django.conf import settings
from accounts.models import User

class Notification(models.Model):

    TYPES = (
        ("MISSION_PUBLIQUE", "Appel à mission public"),
        ("MISSION_PRIVEE", "Appel à mission privé partagé"),
        ("TICKET", "Ticket d'assistance"),
        ("SIGNALEMENT", "Signalement"),
        ("MISSION_APPLICATION", "Candidature à un appel à mission"),
        ("NEW_SOLLICITATION", "Nouvelle invitation ou demande de mise en relation"),
        ("CONTACT_RESPONSE", "Réponse à une invitation ou une demande"),
        ("APPLICATION_ACCEPTED", "Application acceptée"),
        ("CMS_ARTICLE", "Article"),
        ("OPPORTUNITY", "Opportunité"),
        ("ROSTER_VALIDE", "Validation Roster"),
        ("ROSTER_REFUSE", "Refus Roster"),
        ("SANCTION", "Sanction ou information qualité"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    type = models.CharField(max_length=50, choices=TYPES)
    
    message = models.TextField()

    url = models.CharField(max_length=255, blank=True)

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

class SecteurActivitePourvoyeur(models.Model):
    """Référentiel des secteurs d'activité des pourvoyeurs, géré par le Bureau via l'admin."""

    libelle = models.CharField(max_length=160, unique=True)
    ordre = models.PositiveSmallIntegerField(default=0)
    est_actif = models.BooleanField(default=True)

    class Meta:
        ordering = ("ordre", "libelle")

    def __str__(self):
        return self.libelle


# Profil pourvoyeur  les entreprises,asso ong etc pouvoyeur d'emploie qui creer les missions ou utiliseront la plateforme pour d'autres services

class PourvoyeurProfile(models.Model):

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pourvoyeur_profile"
    )
    statut_onboarding = models.CharField(
        max_length=20,
        choices=[
            ("EMAIL_A_CONFIRMER", "Email à confirmer"),
            ("AUTO", "Auto validé"),
            ("EN_ATTENTE", "En attente"),
            ("VALIDE", "Validé"),
            ("REFUSE", "Refusé"),
            ("SUSPENDU", "Suspendu"),
        ],
        default="EN_ATTENTE"
    )
    logo = SecureImageField(upload_to="clients/logos/", max_side=800, blank=True, null=True)  # 👈 AJOUT

    nom_entreprise = models.CharField(max_length=255)
    secteur_activite = models.CharField(max_length=255, blank=True)
    secteur_activite_catalogue = models.ForeignKey(
        SecteurActivitePourvoyeur, on_delete=models.PROTECT, null=True, blank=True, related_name="pourvoyeurs"
    )
    secteur_activite_autre = models.CharField(
        max_length=160, blank=True, help_text="Secteur précisé quand « Autre » est choisi."
    )

    email_pro = models.EmailField(unique=True)
    telephone_pro = models.CharField(max_length=50, blank=True)

    nom_contact = models.CharField(max_length=255)
    fonction_contact = models.CharField(max_length=255, blank=True)

    est_verifie = models.BooleanField(default=False)
    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="pourvoyeurs_valides"
    )

    cree_le = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.nom_entreprise

    @property
    def secteur_activite_affiche(self):
        if self.secteur_activite_catalogue_id:
            return self.secteur_activite_catalogue.libelle
        return self.secteur_activite_autre or self.secteur_activite


