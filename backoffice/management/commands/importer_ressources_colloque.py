"""Publie le programme du 1er Colloque scientifique international (15-17 décembre 2026) comme UNE ressource.

Le fichier principal est PROGRAMME_SCIENTIFIQUE_DETAILLE.pdf ; les programmes de chaque jour et de chaque
salle y sont joints comme documents (nom + fichier).

    python manage.py importer_ressources_colloque --dry-run     # montre ce qui serait créé
    python manage.py importer_ressources_colloque               # lit docs/1-colloque/pdf
    python manage.py importer_ressources_colloque --dossier /chemin/des/pdf

Relançable sans risque : la ressource existante (même titre) n'est pas recréée, seuls les documents
manquants lui sont ajoutés. La ressource est publique (hors espace membres) et ne notifie personne.
"""

import re
from pathlib import Path

from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from cms.models import Resource, ResourceDocument

TITRE_FR = "Colloque AMEE – Programme scientifique détaillé (15-17 décembre 2026)"
TITRE_EN = "AMEE Colloquium – Detailed scientific programme (15-17 December 2026)"

DESCRIPTION_FR = """1er Colloque scientifique international sur les évaluations environnementales et sociales au Mali et en Afrique.

Dates : du mardi 15 au jeudi 17 décembre 2026.
Lieu : Hôtel du Millénium, ACI 2000, Bamako.
Thème : « Les évaluations environnementales et sociales face aux transitions écologiques, économiques et sécuritaires en Afrique ».

Le document principal est le programme scientifique détaillé des trois journées : horaires, communications, auteurs, structures, pays, modération et format (en présentiel ou en ligne), pour la grande salle et les deux petites salles.

Au programme :
• Jour 1 (15 décembre) : cérémonie d'ouverture, plénière de haut niveau n° 1 sur la performance des cadres nationaux de gestion des évaluations environnementales et sociales, sessions parallèles (axes 1, 2 et 3), table ronde stratégique n° 1 (climat, biodiversité et résilience des territoires), session posters n° 1.
• Jour 2 (16 décembre) : plénière de haut niveau n° 2 (cohésion sociale et innovation), sessions parallèles (axes 3 et 4), table ronde stratégique n° 2 (finance climatique), session posters n° 2, synthèse et recommandations intermédiaires.
• Jour 3 (17 décembre) : plénière de haut niveau n° 3 (réinstallation involontaire), sessions parallèles (axes 5 et 6), table ronde stratégique n° 3 (professionnalisation, données, innovation et participation des communautés), rapport général, projet de Déclaration scientifique de Bamako, remise des attestations et cérémonie de clôture.

Axes scientifiques : 1. Fondements théoriques et évolution des EES ; 2. Gouvernance, cadres juridiques et institutionnels ; 3. EES, changements climatiques et biodiversité ; 4. Dimensions sociales, foncières et sécuritaires ; 5. Innovations méthodologiques et outils ; 6. Formation, éthique et professionnalisation.

Documents joints : le programme de chaque salle (grande salle, petite salle 1, petite salle 2) pour chacune des trois journées."""

DESCRIPTION_EN = """1st International Scientific Colloquium on environmental and social assessments in Mali and Africa.

Dates: Tuesday 15 to Thursday 17 December 2026.
Venue: Hôtel du Millénium, ACI 2000, Bamako.
Theme: "Environmental and social assessments facing ecological, economic and security transitions in Africa".

The main document is the detailed scientific programme of the three days: times, papers, authors, affiliations, countries, chairs and format (in person or online), for the main hall and both small rooms.

Programme:
• Day 1 (15 December): opening ceremony, high-level plenary no. 1 on the performance of national environmental and social assessment frameworks, parallel sessions (axes 1, 2 and 3), strategic round table no. 1 (climate, biodiversity and territorial resilience), poster session no. 1.
• Day 2 (16 December): high-level plenary no. 2 (social cohesion and innovation), parallel sessions (axes 3 and 4), strategic round table no. 2 (climate finance), poster session no. 2, interim summary and recommendations.
• Day 3 (17 December): high-level plenary no. 3 (involuntary resettlement), parallel sessions (axes 5 and 6), strategic round table no. 3 (professionalisation, data, innovation and community participation), general report, draft Bamako Scientific Declaration, certificates and closing ceremony.

Scientific axes: 1. Theoretical foundations and evolution of ESA; 2. Governance, legal and institutional frameworks; 3. ESA, climate change and biodiversity; 4. Social, land and security dimensions; 5. Methodological innovations and tools; 6. Training, ethics and professionalisation.

Attached documents: the programme of each room (main hall, small room 1, small room 2) for each of the three days."""

JOURS = {1: "mardi 15 décembre", 2: "mercredi 16 décembre", 3: "jeudi 17 décembre"}
SALLES = {"grande": "Grande salle", "petite_1": "Petite salle 1", "petite_2": "Petite salle 2"}


def _fiche(nom):
    """Identifie un fichier : 'programme' ou (jour, salle). Tolère espaces et majuscules dans le nom."""
    n = re.sub(r"[\s_]+", "_", nom.lower())
    if n.startswith("programme_scientifique"):
        return "programme"
    m = re.match(r"jour_(\d)_.*?(grande_salle|petite_salle_(\d))", n)
    if not m or int(m.group(1)) not in JOURS:
        return None
    salle = "grande" if m.group(2) == "grande_salle" else f"petite_{m.group(3)}"
    return (int(m.group(1)), salle) if salle in SALLES else None


def _titre_document(fiche):
    jour, salle = fiche
    return f"Jour {jour} ({JOURS[jour]}) – {SALLES[salle]}"


class Command(BaseCommand):
    help = "Publie le programme du colloque (15-17 décembre 2026) comme une ressource publique, avec les programmes par salle en documents joints."

    def add_arguments(self, parser):
        parser.add_argument("--dossier", default=str(Path(settings.BASE_DIR) / "docs" / "1-colloque" / "pdf"))
        parser.add_argument("--dry-run", action="store_true", help="affiche sans rien créer")

    def handle(self, *args, dossier, dry_run, **options):
        dossier = Path(dossier)
        if not dossier.is_dir():
            raise CommandError(f"Dossier introuvable : {dossier}")
        trouves = {}
        for pdf in sorted(dossier.glob("*.pdf")):
            fiche = _fiche(pdf.name)
            if fiche is None:
                self.stdout.write(self.style.WARNING(f"Ignoré (nom non reconnu) : {pdf.name}"))
            elif fiche in trouves:
                self.stdout.write(self.style.WARNING(f"Ignoré (doublon de {trouves[fiche].name}) : {pdf.name}"))
            else:
                trouves[fiche] = pdf

        principal = trouves.pop("programme", None)
        ressource = Resource.objects.filter(titre_fr=TITRE_FR).first()
        if ressource is None and principal is None:
            raise CommandError("PROGRAMME_SCIENTIFIQUE_DETAILLE.pdf est introuvable : la ressource n'a pas de fichier principal.")

        if ressource is None:
            self.stdout.write(f"+ Ressource : {TITRE_FR}  <-  {principal.name}")
            if not dry_run:
                ressource = Resource(
                    titre_fr=TITRE_FR, titre_en=TITRE_EN, description_fr=DESCRIPTION_FR, description_en=DESCRIPTION_EN,
                    categorie="AUTRE", reserve_aux_membres=False, publie=True,
                )
                self._enregistrer(ressource.fichier, principal)
                ressource.save()
        else:
            self.stdout.write(f"= Ressource déjà là : {TITRE_FR}")

        existants = set(ressource.documents.values_list("titre", flat=True)) if ressource else set()
        ajoutes = 0
        for fiche in sorted(trouves):
            titre = _titre_document(fiche)
            if titre in existants:
                self.stdout.write(f"  = document déjà là : {titre}")
                continue
            self.stdout.write(f"  + document : {titre}  <-  {trouves[fiche].name}")
            if not dry_run:
                document = ResourceDocument(ressource=ressource, titre=titre)
                self._enregistrer(document.fichier, trouves[fiche])
                document.save()
                ajoutes += 1
        self.stdout.write(self.style.SUCCESS(
            "Simulation terminée, rien créé." if dry_run else f"Terminé : {ajoutes} document(s) ajouté(s)."))

    @staticmethod
    def _enregistrer(champ, pdf):
        with pdf.open("rb") as flux:
            champ.save(re.sub(r"\s+", "_", pdf.name), File(flux), save=False)
