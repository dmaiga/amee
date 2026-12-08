"""Résumé anonymisé des évaluations, pour le consultant (cahier des charges: amélioration continue).

Le résumé n'est communiqué qu'à partir de 10 évaluations: en dessous, une moyenne ou un
commentaire permettrait de reconnaître le pourvoyeur d'emploi qui l'a donné. Il ne contient jamais
de nom de pourvoyeur, de mission ni de date.
"""
from django.db.models import Avg, Count, F, Q

from quality_control.models import Feedback

SEUIL_EVALUATIONS = 10
MAX_COMMENTAIRES = 15


def evaluations_du_consultant(consultant):
    return Feedback.objects.filter(Q(contact_request__consultant=consultant) | Q(application__consultant=consultant))


def resume_evaluations(consultant):
    """Dictionnaire du résumé, ou {"disponible": False, ...} sous le seuil (sans aucun détail)."""
    evaluations = evaluations_du_consultant(consultant)
    total = evaluations.count()

    if total < SEUIL_EVALUATIONS:
        return {"disponible": False, "total": total, "seuil": SEUIL_EVALUATIONS, "manque": SEUIL_EVALUATIONS - total}

    repartition = {n: 0 for n in range(5, 0, -1)}
    for ligne in evaluations.values("note").annotate(n=Count("id")):
        if ligne["note"] in repartition:
            repartition[ligne["note"]] = ligne["n"]

    commentaires = list(
        evaluations.exclude(commentaire="").order_by("?").values_list("note", "commentaire")[:MAX_COMMENTAIRES]
    )

    return {
        "disponible": True,
        "total": total,
        "seuil": SEUIL_EVALUATIONS,
        "moyenne": round(evaluations.aggregate(m=Avg("note"))["m"], 1),
        "repartition": [
            {"note": note, "nombre": nombre, "pourcentage": round(100 * nombre / total)}
            for note, nombre in repartition.items()
        ],
        "taux_sans_incident": round(100 * (
            evaluations.filter(incident_signale=False)
            .exclude(contact_request__signalements__auteur=F("pourvoyeur_id"))
            .count()
        ) / total),
        # tirés au hasard et sans date: l'ordre ne trahit pas la chronologie des missions
        "commentaires": [{"note": note, "texte": texte} for note, texte in commentaires],
    }
