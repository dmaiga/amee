"""Convertit des documents Word (.docx) en PDF, sans Word ni LibreOffice.

Usage :
    python scripts/docx_vers_pdf.py docs/1-colloque              # tous les .docx du dossier
    python scripts/docx_vers_pdf.py a.docx b.docx --sortie /tmp  # fichiers choisis, dossier de sortie

Le PDF est écrit à côté du .docx (même nom), sauf avec --sortie. Un PDF plus récent que son
.docx est laissé tel quel, sauf avec --force.

Outil de développement (python-docx et reportlab sont dans requirements-dev.txt), pas utilisé par
le site. Il reprend ce que contiennent les programmes du colloque : paragraphes (gras, italique,
couleur, taille, alignement), tableaux (fusions, fond des cellules, ligne d'en-tête répétée),
sauts de page et format de page. Pas de rendu fidèle des images, listes numérotées, notes de bas de
page ni zones de texte : pour un document plus riche, passer par Word (Fichier > Exporter).
"""

import argparse
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph as DocxParagraph
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table as PdfTable, TableStyle

TAILLE_PAR_DEFAUT = 10
ALIGNEMENTS = {
    WD_ALIGN_PARAGRAPH.CENTER: TA_CENTER,
    WD_ALIGN_PARAGRAPH.RIGHT: TA_RIGHT,
    WD_ALIGN_PARAGRAPH.JUSTIFY: TA_JUSTIFY,
}


def _couleur(valeur):
    """Couleur hexadécimale Word (« 1F4E79 ») -> reportlab, ou None si absente / automatique."""
    if not valeur or str(valeur).lower() in ("auto", "none"):
        return None
    return colors.HexColor("#" + str(valeur))


def _propriete(paragraphe, nom):
    """Valeur d'une propriété de paragraphe, en remontant la chaîne des styles."""
    style = paragraphe.style
    while style is not None:
        valeur = getattr(style.paragraph_format, nom)
        if valeur is not None:
            return valeur
        style = style.base_style
    return None


def _police(run, paragraphe, attribut):
    """Attribut de police d'un passage (bold, italic, size), avec repli sur les styles."""
    valeur = getattr(run.font, attribut)
    if valeur is not None:
        return valeur
    for style in (run.style, paragraphe.style):
        while style is not None:
            valeur = getattr(style.font, attribut, None)
            if valeur is not None:
                return valeur
            style = style.base_style
    return None


def _marquage(paragraphe):
    """Texte du paragraphe en balises reportlab (gras, italique, couleur, taille), et sa taille dominante."""
    morceaux, taille = [], None
    for run in paragraphe.runs:
        texte = escape(run.text).replace("\n", "<br/>")
        if run.element.findall(qn("w:br")):
            texte += "<br/>" * len(run.element.findall(qn("w:br")))
        if not texte:
            continue
        pt = _police(run, paragraphe, "size")
        if pt is not None:
            taille = taille or pt.pt
        attributs = []
        if pt is not None:
            attributs.append(f'size="{pt.pt:g}"')
        couleur = run.font.color.rgb if run.font.color is not None and run.font.color.type is not None else None
        if couleur is None and paragraphe.style.font.color is not None and paragraphe.style.font.color.type is not None:
            couleur = paragraphe.style.font.color.rgb
        if couleur is not None:
            attributs.append(f'color="#{couleur}"')
        if attributs:
            texte = f"<font {' '.join(attributs)}>{texte}</font>"
        if _police(run, paragraphe, "bold"):
            texte = f"<b>{texte}</b>"
        if _police(run, paragraphe, "italic"):
            texte = f"<i>{texte}</i>"
        if run.font.underline:
            texte = f"<u>{texte}</u>"
        morceaux.append(texte)
    return "".join(morceaux), taille


def _style(paragraphe, taille):
    taille = taille or TAILLE_PAR_DEFAUT
    avant = _propriete(paragraphe, "space_before")
    apres = _propriete(paragraphe, "space_after")
    return ParagraphStyle(
        "p", fontName="Helvetica", fontSize=taille, leading=taille * 1.25,
        alignment=ALIGNEMENTS.get(paragraphe.alignment or _propriete(paragraphe, "alignment"), TA_LEFT),
        spaceBefore=avant.pt if avant is not None else 0,
        spaceAfter=apres.pt if apres is not None else 3,
        keepWithNext=bool(_propriete(paragraphe, "keep_with_next")),   # un titre ne reste pas seul en bas de page
    )


def _saut_de_page(paragraphe):
    return any(br.get(qn("w:type")) == "page" for br in paragraphe._p.iter(qn("w:br")))


def _paragraphe(paragraphe, dans_tableau=False):
    """Éléments reportlab d'un paragraphe Word."""
    marque, taille = _marquage(paragraphe)
    elements = []
    if not dans_tableau and paragraphe.paragraph_format.page_break_before:
        elements.append(PageBreak())
    if marque.strip():
        elements.append(Paragraph(marque, _style(paragraphe, taille)))
    elif not dans_tableau:
        elements.append(Spacer(1, (taille or TAILLE_PAR_DEFAUT) * 1.25))   # ligne vide = espace
    if not dans_tableau and _saut_de_page(paragraphe):
        elements.append(PageBreak())
    return elements


def _fond(cellule):
    shd = cellule._tc.tcPr.find(qn("w:shd")) if cellule._tc.tcPr is not None else None
    return _couleur(shd.get(qn("w:fill"))) if shd is not None else None


def _tableau(tableau, largeur_utile):
    """Table reportlab : cellules fusionnées, fonds, quadrillage, en-tête répété."""
    lignes, styles = [], []
    grille = tableau._tbl.tblGrid.findall(qn("w:gridCol"))
    largeurs = [int(c.get(qn("w:w"))) for c in grille]
    total = sum(largeurs) or 1
    largeurs = [largeur_utile * w / total for w in largeurs]
    for i, ligne in enumerate(tableau.rows):
        cellules, vues = [], set()
        for j, cellule in enumerate(ligne.cells):
            if id(cellule._tc) in vues:      # cellule fusionnée: déjà placée
                cellules.append("")
                continue
            vues.add(id(cellule._tc))
            contenu = []
            for p in cellule.paragraphs:
                contenu += _paragraphe(p, dans_tableau=True)
            cellules.append(contenu or "")
            fond = _fond(cellule)
            if fond is not None:
                styles.append(("BACKGROUND", (j, i), (j, i), fond))
            etendue = cellule._tc.grid_span
            if etendue > 1:
                styles.append(("SPAN", (j, i), (j + etendue - 1, i)))
        lignes.append(cellules + [""] * (len(largeurs) - len(cellules)))
    table = PdfTable(lignes, colWidths=largeurs, repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#999999")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        *styles,
    ]))
    return table


def convertir(source: Path, destination: Path):
    document = Document(str(source))
    section = document.sections[0]
    largeur, hauteur = section.page_width.pt, section.page_height.pt
    marges = [section.left_margin.pt, section.right_margin.pt, section.top_margin.pt, section.bottom_margin.pt]
    pdf = SimpleDocTemplate(
        str(destination), pagesize=(largeur, hauteur), title=source.stem.replace("_", " "),
        leftMargin=marges[0], rightMargin=marges[1], topMargin=marges[2], bottomMargin=marges[3],
    )
    elements = []
    for enfant in document.element.body.iterchildren():
        if enfant.tag == qn("w:p"):
            elements += _paragraphe(DocxParagraph(enfant, document))
        elif enfant.tag == qn("w:tbl"):
            elements.append(_tableau(Table(enfant, document), largeur - marges[0] - marges[1]))
            elements.append(Spacer(1, 6))
    pdf.build(elements)


def main(arguments=None):
    analyseur = argparse.ArgumentParser(description="Convertit des .docx en PDF (sans Word).")
    analyseur.add_argument("chemins", nargs="+", type=Path, help="fichiers .docx ou dossiers qui en contiennent")
    analyseur.add_argument("--sortie", type=Path, help="dossier des PDF (par défaut : à côté du .docx)")
    analyseur.add_argument("--force", action="store_true", help="refaire aussi les PDF plus récents que leur .docx")
    options = analyseur.parse_args(arguments)

    sources = []
    for chemin in options.chemins:
        sources += sorted(chemin.glob("*.docx")) if chemin.is_dir() else [chemin]
    sources = [s for s in sources if not s.name.startswith("~$")]   # fichiers verrou de Word
    if not sources:
        print("Aucun fichier .docx trouvé.", file=sys.stderr)
        return 1
    if options.sortie:
        options.sortie.mkdir(parents=True, exist_ok=True)

    echecs = 0
    for source in sources:
        destination = (options.sortie or source.parent) / f"{source.stem}.pdf"
        if destination.exists() and not options.force and destination.stat().st_mtime >= source.stat().st_mtime:
            print(f"= {destination.name} (à jour)")
            continue
        try:
            convertir(source, destination)
            print(f"+ {destination.name}")
        except Exception as erreur:   # un fichier abîmé ne doit pas arrêter les autres
            echecs += 1
            print(f"! {source.name} : {erreur}", file=sys.stderr)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
