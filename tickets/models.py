"""Tickets d'assistance entre le Bureau et les utilisateurs de la plateforme.

Un ticket est toujours un échange avec le Bureau: utilisateur → Bureau, Bureau → utilisateur,
ou interne entre membres du Bureau. Les échanges entre consultants et pourvoyeurs relèvent
de la messagerie, jamais du ticket.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q

from amee import uploads
from amee.fields import SecureFileField


class Ticket(models.Model):

    STATUT_CHOICES = (
        ("OUVERT", "Ouvert"),
        ("EN_COURS", "En cours"),
        ("RESOLU", "Résolu"),
    )
    CATEGORIE_CHOICES = (
        ("QUESTION", "Question"),
        ("PROBLEME", "Problème technique"),
        ("COMPTE", "Mon compte ou mon adhésion"),
        ("PAIEMENT", "Paiement ou cotisation"),
        ("MISSION", "Mission, invitation ou mise en relation"),
        ("AUTRE", "Autre"),
    )

    sujet = models.CharField(max_length=200)
    categorie = models.CharField(max_length=20, choices=CATEGORIE_CHOICES, default="QUESTION")
    statut = models.CharField(max_length=20, choices=STATUT_CHOICES, default="OUVERT")

    # Utilisateur concerné (hors Bureau); vide pour un ticket interne au Bureau.
    utilisateur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE, related_name="tickets"
    )
    ouvert_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="tickets_ouverts"
    )
    assigne_a = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="tickets_assignes"
    )
    interne = models.BooleanField(default=False, help_text="Visible des seuls membres du Bureau.")

    # Dernière ouverture du ticket par l'utilisateur concerné : sert à repérer les réponses du Bureau qu'il n'a pas vues.
    lu_par_utilisateur_le = models.DateTimeField(null=True, blank=True)

    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-mis_a_jour_le"]
        constraints = [
            models.CheckConstraint(
                condition=(Q(interne=True, utilisateur__isnull=True) | Q(interne=False, utilisateur__isnull=False)),
                name="ticket_interne_ou_utilisateur",
            ),
        ]

    def __str__(self):
        return f"#{self.pk} {self.sujet}"


class TicketMessage(models.Model):

    ticket = models.ForeignKey(Ticket, on_delete=models.CASCADE, related_name="messages")
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="messages_ticket"
    )
    texte = models.TextField(max_length=5000)
    fichier = SecureFileField(
        upload_to="tickets/pieces/", profile=uploads.PIECE_JUSTIFICATIVE, private=True, blank=True
    )
    nom_fichier = models.CharField(max_length=120, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cree_le", "pk"]

    def __str__(self):
        return f"Message #{self.pk} du ticket #{self.ticket_id}"
