"""E-mails affichés dans la console (développement) avec les destinataires en copie cachée.

Le serveur d'e-mails de Django ne montre jamais l'en-tête Bcc (c'est son rôle : le cacher aux autres
destinataires) ; en développement on veut pourtant vérifier à qui un message part vraiment.
"""
from django.core.mail.backends.console import EmailBackend as ConsoleBackend


class EmailBackend(ConsoleBackend):
    def write_message(self, message):
        super().write_message(message)
        if message.bcc:
            self.stream.write("[Copie cachée (Bcc), non visible des destinataires : %s]\n" % ", ".join(message.bcc))
            self.stream.write("-" * 79 + "\n")
            self.stream.flush()
