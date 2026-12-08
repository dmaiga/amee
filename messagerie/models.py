"""Messagerie interne entre deux utilisateurs en relation acceptée.

Une conversation relie deux personnes (pourvoyeur ↔ consultant ou consultant ↔ consultant).
Elle ne peut recevoir de messages que tant qu'une demande de mise en relation acceptée les
relie et qu'aucun blocage n'existe; sinon elle reste lisible en lecture seule.
Les échanges avec le Bureau passent par les tickets, jamais par cette messagerie.
"""
from django.conf import settings
from django.db import models
from django.db.models import F, Q

from amee import uploads
from amee.fields import SecureFileField


class Conversation(models.Model):
    # Toujours rangés par identifiant croissant: une seule conversation par paire.
    participant_a = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations_a"
    )
    participant_b = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="conversations_b"
    )
    cree_le = models.DateTimeField(auto_now_add=True)
    dernier_message_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-dernier_message_le", "-cree_le"]
        constraints = [
            models.UniqueConstraint(fields=["participant_a", "participant_b"], name="unique_conversation_paire"),
            models.CheckConstraint(condition=Q(participant_a__lt=F("participant_b")), name="conversation_paire_ordonnee"),
        ]

    def __str__(self):
        return f"Conversation {self.participant_a_id}-{self.participant_b_id}"

    def interlocuteur(self, user):
        return self.participant_b if user.pk == self.participant_a_id else self.participant_a

    def a_pour_participant(self, user):
        return user.pk in (self.participant_a_id, self.participant_b_id)


class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    auteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="messages_envoyes"
    )
    texte = models.TextField(blank=True, max_length=5000)
    fichier = SecureFileField(
        upload_to="messagerie/pieces/", profile=uploads.MESSAGERIE, private=True, blank=True
    )
    nom_fichier = models.CharField(max_length=120, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)
    lu_le = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["cree_le", "pk"]
        constraints = [
            models.CheckConstraint(condition=~Q(texte="") | ~Q(fichier=""), name="message_texte_ou_fichier"),
        ]

    def __str__(self):
        return f"Message #{self.pk}"
