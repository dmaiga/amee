"""Référentiels du formulaire d'intégration au roster (cahier des charges, structure d'inscription).

La liste des mots-clés d'expertise est utilisée dans le formulaire du consultant
et comme filtre simple de la liste roster du backoffice. Les codes déjà choisis
par les profils doivent être conservés lors d'un changement de libellé.
"""
import re

from django.core.exceptions import ValidationError

# Niveaux du Cadre européen commun de référence pour les langues (CECRL).
NIVEAUX_CECRL = [
    ("MATERNELLE", "Langue maternelle"),
    ("C2", "C2 - Maîtrise"),
    ("C1", "C1 - Autonome (avancé)"),
    ("B2", "B2 - Indépendant (courant)"),
    ("B1", "B1 - Indépendant (intermédiaire)"),
    ("A2", "A2 - Élémentaire"),
    ("A1", "A1 - Débutant"),
]
NIVEAU_ABREGE = {"MATERNELLE": "langue maternelle"}

# Niveau de langue, en mots simples (choisi à la candidature). Les niveaux CECRL déjà enregistrés restent valides.
NIVEAUX_LANGUE = [
    ("DEBUTANT", "Débutant"),
    ("MOYEN", "Moyen"),
    ("COURANT", "Courant"),
    ("MAITRISE", "Maîtrise ou langue maternelle"),
]
_NIVEAU_SIMPLE = {
    "A1": "DEBUTANT", "A2": "DEBUTANT", "B1": "MOYEN", "B2": "COURANT",
    "C1": "MAITRISE", "C2": "MAITRISE", "MATERNELLE": "MAITRISE",
}
_LIBELLES_NIVEAU = {
    "DEBUTANT": "débutant", "MOYEN": "moyen", "COURANT": "courant", "MAITRISE": "maîtrise",
}


def niveau_simple(code):
    """Niveau en mots simples correspondant à un niveau enregistré (ancien CECRL ou nouvelle échelle)."""
    return _NIVEAU_SIMPLE.get(code, code if code in _LIBELLES_NIVEAU else "")


def libelle_niveau(code):
    """« maîtrise », « moyen »… pour le texte lisible du profil ; vide si le niveau est inconnu."""
    return _LIBELLES_NIVEAU.get(niveau_simple(code), "")

LANGUES = [
    ("fr", "Français"),
    ("en", "Anglais"),
    ("bm", "Bambara"),
    ("ar", "Arabe"),
    ("pt", "Portugais"),
    ("es", "Espagnol"),
]

# Mots-clés d'expertise standardisés (pas de virgule dans les libellés).
MOTS_CLES = [
    ("eies", "Étude d'impact environnemental et social (EIES)"),
    ("audit", "Audit environnemental"),
    ("pges", "Plan de gestion environnementale et sociale (PGES)"),
    ("ees", "Évaluation environnementale stratégique"),
    ("reinstallation", "Plan d'action de réinstallation"),
    ("participation", "Consultation et participation du public"),
    ("eau", "Eau et assainissement"),
    ("mines", "Mines et carrières"),
    ("agriculture", "Agriculture et élevage"),
    ("energie", "Énergie"),
    ("infrastructures", "Infrastructures et transport"),
    ("biodiversite", "Biodiversité et aires protégées"),
    ("climat", "Changement climatique"),
    ("pollution", "Déchets et pollution"),
    ("hse", "Hygiène sécurité et environnement (HSE)"),
    ("genre", "Genre et inclusion sociale"),
    ("suivi_evaluation", "Suivi-évaluation"),
    ("sig", "Cartographie et SIG"),
    ("normes", "Normes de la Banque mondiale et de l'IFC"),
    ("foresterie", "Foresterie"),
]
MAX_MOTS_CLES = 10

_LIBELLES_LANGUES = dict(LANGUES)
_LIBELLES_MOTS_CLES = dict(MOTS_CLES)


def libelles_mots_cles(codes):
    return [_LIBELLES_MOTS_CLES[c] for c in codes if c in _LIBELLES_MOTS_CLES]


def texte_langues(niveaux, autre_nom=""):
    """{"fr": "MATERNELLE", "en": "B2"} -> « Français (langue maternelle), Anglais (B2) »."""
    parties = []
    for code, libelle in LANGUES:
        niveau = niveaux.get(code)
        if niveau:
            parties.append(f"{libelle} ({NIVEAU_ABREGE.get(niveau, niveau)})")
    niveau_autre = niveaux.get("autre")
    if niveau_autre and autre_nom:
        parties.append(f"{autre_nom} ({NIVEAU_ABREGE.get(niveau_autre, niveau_autre)})")
    return ", ".join(parties)


def normaliser_telephone(valeur):
    """Numéro international avec indicatif pays: « +223 70 00 00 00 » -> « +22370000000 »."""
    if not valeur:
        return ""
    numero = re.sub(r"[\s.\-()]", "", valeur)
    if numero.startswith("00"):
        numero = "+" + numero[2:]
    if not re.fullmatch(r"\+[1-9]\d{6,14}", numero):
        raise ValidationError("Indiquez le numéro avec l'indicatif du pays, par exemple +223 70 00 00 00.")
    return numero
