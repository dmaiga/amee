from django.conf import settings
from django.db import models


class TypeCourrier(models.TextChoices):
    """Les e-mails que la plateforme sait envoyer. Le canal de chacun est fixé dans `amee/courrier.py`."""

    CONFIRMATION_INSCRIPTION = "CONFIRMATION_INSCRIPTION", "Confirmation d'adresse (inscription)"
    ACCES_MOT_DE_PASSE = "ACCES_MOT_DE_PASSE", "Lien pour définir le mot de passe"
    REINITIALISATION_MOT_DE_PASSE = "REINITIALISATION_MOT_DE_PASSE", "Mot de passe oublié"
    NEWSLETTER_CONFIRMATION = "NEWSLETTER_CONFIRMATION", "Confirmation d'abonnement à la lettre"
    CONTACT_SITE = "CONTACT_SITE", "Message du formulaire de contact"
    COMPTE_EXISTANT = "COMPTE_EXISTANT", "Compte déjà existant pour cette adresse"
    ADHESION_ENREGISTREE = "ADHESION_ENREGISTREE", "Adhésion enregistrée"
    MISE_EN_RELATION_DEMANDEE = "MISE_EN_RELATION_DEMANDEE", "Demande de mise en relation"
    MISE_EN_RELATION_REPONSE = "MISE_EN_RELATION_REPONSE", "Réponse à une mise en relation"
    MISSION_CONFIRMEE = "MISSION_CONFIRMEE", "Mission confirmée"
    DEMANDE_RETOUR = "DEMANDE_RETOUR", "Demande de retour d'expérience"
    TICKET = "TICKET", "Message du Bureau (ticket)"
    INCIDENT_AFFECTE = "INCIDENT_AFFECTE", "Dossier de signalement confié à un enquêteur"
    SANCTION = "SANCTION", "Information sur une sanction"


class EmailEnFile(models.Model):
    """Un e-mail déposé en attente d'envoi par la commande `envoyer_courrier_en_file`.

    Le contenu (`corps`) n'est gardé que le temps de l'envoi: il est vidé dès que l'e-mail est parti
    ou abandonné (un e-mail en échec le garde jusqu'à sa remise en file ou sa purge). Ne reste que le journal (destinataire, objet, statut).
    """

    class Statut(models.TextChoices):
        EN_ATTENTE = "EN_ATTENTE", "En attente"
        ENVOYE = "ENVOYE", "Envoyé"
        ECHEC = "ECHEC", "Échec"

    type = models.CharField(max_length=40, choices=TypeCourrier.choices)
    destinataire = models.EmailField()
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
    )
    sujet = models.CharField(max_length=255)
    corps = models.TextField(blank=True)
    statut = models.CharField(max_length=12, choices=Statut.choices, default=Statut.EN_ATTENTE)
    tentatives = models.PositiveSmallIntegerField(default=0)
    derniere_erreur = models.CharField(max_length=500, blank=True)
    prochain_essai_le = models.DateTimeField()
    cree_le = models.DateTimeField(auto_now_add=True)
    envoye_le = models.DateTimeField(null=True, blank=True)
    reference = models.CharField(
        max_length=200, null=True, blank=True, unique=True,
        help_text="Clé d'idempotence: deux dépôts avec la même référence ne produisent qu'un e-mail.",
    )

    class Meta:
        verbose_name = "e-mail en file"
        verbose_name_plural = "e-mails en file"
        ordering = ["prochain_essai_le", "id"]
        indexes = [models.Index(fields=["statut", "prochain_essai_le"])]

    def __str__(self):
        return f"{self.get_type_display()} → {self.destinataire} ({self.get_statut_display()})"
