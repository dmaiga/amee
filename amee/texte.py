"""Nettoyage du texte saisi dans le CMS."""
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
