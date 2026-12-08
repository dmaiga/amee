"""Compte restreint: effet d'une suspension ou d'un bannissement, commun aux consultants et aux pourvoyeurs.

Un compte restreint garde l'accès à ses données, à ses tickets d'assistance et à la lecture de ses
échanges, mais ne peut plus engager de nouvelle relation: publier un appel à mission, postuler, inviter
un consultant ou écrire un message.
"""

MESSAGE_COMPTE_RESTREINT = (
    "Votre compte est restreint: vous ne pouvez pas effectuer cette action pour le moment. "
    "Consultez votre situation ou contactez le Bureau via un ticket d'assistance."
)


def compte_restreint(user):
    return bool(user.is_authenticated and user.statut_qualite in ("SUSPENDU", "BANNI"))
