"""Garde du vocabulaire de l'interface (voir docs/vocabulaire.md)."""
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
EXCLUS = ("/.venv/", "/node_modules/", "/migrations/", "/static/", "/theme/")
# Texte du règlement du roster: validé par l'AMEE, il garde sa formulation d'origine.
REGLEMENT = "web_public/roster/reglement.html"

INTERDITS = [
    (r"mises? en contact", "« mise en relation »"),
    (r"demandes? directes?", "« demande de mise en relation »"),
    (r"Publier une mission", "« Publier un appel à mission »"),
    (r"Nouvelle mission", "« Nouvel appel à mission »"),
    (r"Créer (?:la|une|ma première) mission", "« Publier … appel à mission »"),
    (r"Missions disponibles", "« Appels à mission disponibles »"),
    (r"Collaborations? (?:active|confirmée|directe)", "« Mission en cours / confirmée »"),
    (r"(?<!non )sollicit(?:ation|é|er)", "« invitation / inviter »"),
]


def _texte_visible(contenu):
    contenu = re.sub(r"\{#.*?#\}|\{%\s*comment\s*%\}.*?\{%\s*endcomment\s*%\}|<!--.*?-->", "", contenu, flags=re.S)
    contenu = re.sub(r"<script.*?</script>", "", contenu, flags=re.S)
    contenu = re.sub(r"\{%.*?%\}|\{\{.*?\}\}", " ", contenu, flags=re.S)
    return re.sub(r"<[^>]+>", " ", contenu)


def test_les_gabarits_n_emploient_pas_l_ancien_vocabulaire():
    problemes = []
    for chemin in RACINE.rglob("templates/**/*.html"):
        nom = str(chemin)
        if any(x in nom for x in EXCLUS) or nom.endswith(REGLEMENT):
            continue
        texte = _texte_visible(chemin.read_text(encoding="utf-8"))
        for motif, remplacement in INTERDITS:
            for m in re.finditer(motif, texte, flags=re.I if motif[0].islower() else 0):
                problemes.append(f"{chemin.relative_to(RACINE)}: « {m.group(0)} » → {remplacement}")
    assert not problemes, "\n".join(problemes)


def test_les_libelles_de_modele_suivent_le_glossaire():
    from interactions.models import ContactRequest
    from missions.models import Mission, MissionApplication
    from portals.models import Notification

    libelles = [
        *dict(Mission.TYPE_PUBLICATION).values(), *dict(Mission.STATUT_CHOICES).values(),
        *dict(MissionApplication.STATUT_CHOICES).values(), *dict(ContactRequest.STATUT_CHOICES).values(),
        *dict(Notification.TYPES).values(),
    ]
    assert dict(Mission.TYPE_PUBLICATION)["PRIVEE"].startswith("Appel à mission privé")
    assert dict(ContactRequest.STATUT_CHOICES)["ENVOYE"] == "Invitation envoyée"
    assert not [l for l in libelles if re.search(r"sollicit|mise en contact", l, flags=re.I)]
