"""Nettoyage du texte saisi dans le CMS."""
import re
import unicodedata

# Bloc « Symboles mathématiques alphanumériques » (𝐆𝐫𝐚𝐬, 𝘐𝘵𝘢𝘭𝘪𝘲𝘶𝘦, 𝟏…) : les réseaux sociaux
# l'utilisent pour « mettre en gras », mais ce ne sont pas des lettres : la police du site
# ne les a pas, le navigateur les dessine avec une autre police, le texte devient illisible
# pour les lecteurs d'écran et introuvable par la recherche.
DEBUT, FIN = 0x1D400, 0x1D7FF


def normaliser_texte(texte):
    """Remplace les lettres et chiffres « décoratifs » par les caractères ordinaires.

    Seul ce bloc est touché : les accents, les emojis, les exposants (27ᵉ) et les
    espaces insécables restent tels quels.
    """
    if not texte or not any(DEBUT <= ord(c) <= FIN for c in texte):
        return texte
    return "".join(
        unicodedata.normalize("NFKC", c) if DEBUT <= ord(c) <= FIN else c for c in texte
    )


# Sigles qui restent en majuscules quand un titre est remis en minuscules.
SIGLES = {
    "AMEE", "EES", "EIES", "EESS", "EIE", "EE", "PGES", "APDP", "MESRS", "MEADD", "FHG", "USSGB", "UKB", "ENSUP",
    "ISH", "ACI", "FST", "AG", "AGO", "AGE", "ONG", "PME", "ONU", "UE", "UEMOA", "CEDEAO", "OMVS", "OMVF", "PNUD",
    "UNICEF", "FAO", "OIT", "OMS", "BM", "BAD", "AFD", "GIZ", "USAID", "WAPP", "EEEOA", "AES", "HSE", "QHSE",
    "SG", "DG", "CV", "PDF", "FCFA", "RSE", "ODD", "COP", "GIEC", "SIG", "DGEF", "ANPE", "MALI",
}
SIGLES.discard("MALI")  # un nom de pays s'écrit « Mali »


# Noms propres qui gardent leur majuscule initiale.
PROPRES = {
    "MALI": "Mali", "BAMAKO": "Bamako", "AFRIQUE": "Afrique", "BÉNIN": "Bénin", "BENIN": "Bénin", "NIGER": "Niger",
    "BURKINA": "Burkina", "FASO": "Faso", "SÉNÉGAL": "Sénégal", "GUINÉE": "Guinée", "TOGO": "Togo",
    "MAURITANIE": "Mauritanie", "NIGERIA": "Nigeria", "CÔTE": "Côte", "IVOIRE": "Ivoire", "SAHEL": "Sahel",
    "KAYES": "Kayes", "SIKASSO": "Sikasso", "SÉGOU": "Ségou", "MOPTI": "Mopti", "TOMBOUCTOU": "Tombouctou",
    "GAO": "Gao", "KIDAL": "Kidal", "KOULIKORO": "Koulikoro", "NIGER": "Niger",
}


def _mot(m):
    parts = re.split(r"([-/])", m.group(0))
    sortie = []
    for part in parts:
        if part in ("-", "/") or not part:
            sortie.append(part)
        elif part.upper() in SIGLES or (any(c.isdigit() for c in part) and part.isupper()):
            sortie.append(part)
        else:
            sortie.append(PROPRES.get(part.upper(), part.lower()))
    return "".join(sortie)


def adoucir_majuscules(titre):
    """Titre écrit tout en majuscules → « Première lettre en majuscule, le reste en minuscules ».

    Ne touche qu'un titre dont presque toutes les lettres sont des majuscules ; les sigles connus
    (AMEE, EES…), les noms de pays et de villes usuels et les références chiffrées gardent leur forme.
    Un titre déjà normal (« L'AMEE participe… ») n'est jamais modifié.
    """
    if not titre:
        return titre
    lettres = [c for c in titre if c.isalpha()]
    if len(lettres) < 6 or sum(c.isupper() for c in lettres) / len(lettres) < 0.8:
        return titre
    texte = re.sub(r"\w+(?:[-/]\w+)*", _mot, titre)
    # Première lettre en majuscule (après un éventuel emoji ou symbole), sauf titre commençant par un chiffre
    for i, c in enumerate(texte):
        if c.isdigit():
            return texte
        if c.isalpha():
            return texte[:i] + c.upper() + texte[i + 1:]
    return texte
