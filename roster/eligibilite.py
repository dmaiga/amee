"""Règles d'éligibilité au Roster (cahier des charges, section « Conditions d'éligibilité »).

Option 1: licence ou plus en environnement (ou domaine social/connexe) et 2 ans d'expérience.
Option 2: 5 ans d'expérience avec un autre diplôme; le dossier est soumis au Conseil.

Ce calcul n'est qu'une aide à la décision: l'éligibilité est décidée par le Bureau
(`ConsultantProfile.decider_eligibilite`).
"""
from collections import namedtuple

OPTION1 = "OPTION1"
OPTION2 = "OPTION2"
NON_ELIGIBLE = "NON_ELIGIBLE"
INCOMPLET = "INCOMPLET"

EXPERIENCE_OPTION1 = 2
EXPERIENCE_OPTION2 = 5
NIVEAUX_SUPERIEURS = ("LICENCE", "MASTER", "DOCTORAT")

Evaluation = namedtuple("Evaluation", "resultat explication")


def _annees(n):
    return f"{n} an{'s' if n > 1 else ''}"


def evaluer(niveau, en_environnement, annees_experience):
    if annees_experience is None or not niveau:
        return Evaluation(INCOMPLET, "Diplôme ou années d'expérience non renseignés.")

    diplome_option1 = niveau in NIVEAUX_SUPERIEURS and en_environnement

    if diplome_option1 and annees_experience >= EXPERIENCE_OPTION1:
        return Evaluation(OPTION1, f"Option 1: diplôme supérieur en environnement et {_annees(annees_experience)} d'expérience (2 ans requis).")

    if annees_experience >= EXPERIENCE_OPTION2:
        return Evaluation(
            OPTION2,
            f"Option 2: {_annees(annees_experience)} d'expérience (5 ans requis) avec un diplôme hors du critère de l'option 1. "
            "Le dossier doit être soumis au Conseil.",
        )

    if diplome_option1:
        manque = EXPERIENCE_OPTION1 - annees_experience
        return Evaluation(NON_ELIGIBLE, f"Diplôme conforme à l'option 1, mais il manque {_annees(manque)} d'expérience (2 ans requis).")

    manque = EXPERIENCE_OPTION2 - annees_experience
    return Evaluation(
        NON_ELIGIBLE,
        f"Diplôme hors du critère de l'option 1: il faut 5 ans d'expérience, il en manque {_annees(manque)}.",
    )
