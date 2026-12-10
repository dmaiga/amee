"""Envoie la lettre d'information aux abonnés (à planifier toutes les 15 minutes).

À chaque passage : (1) poursuit l'envoi en cours, par lots (nouveautés ou mise en avant lancée par le Bureau) ;
(2) sinon, s'il y a des publications du site pas encore annoncées (datées du 15/12/2026 ou après, voir
NEWSLETTER_A_PARTIR_DU) et que le délai de regroupement est passé, compose et envoie l'e-mail des nouveautés.
Sans rien à envoyer, le passage ne fait rien. Chaque publication n'est annoncée qu'une fois.
"""
from django.conf import settings
from django.core.management.base import BaseCommand

from web_public import newsletter
from web_public.models import AbonneNewsletter


class Command(BaseCommand):
    help = "Envoie aux abonnés les nouvelles publications du site et les mises en avant lancées par le Bureau."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Montre ce qui serait envoyé, sans rien envoyer ni marquer.")
        parser.add_argument("--lot", type=int, default=settings.NEWSLETTER_LOT_MAX,
                            help="Nombre maximum d'envois par passage (limite de l'hébergeur).")
        parser.add_argument("--sujet", help="Objet de l'e-mail des nouveautés (sinon: déduit des publications).")

    def handle(self, *args, dry_run=False, lot=None, sujet=None, **options):
        if dry_run:
            return self.simuler(lot)

        edition = newsletter.preparer_edition(sujet)
        if edition is None:
            self.stdout.write("Rien à envoyer.")
            return
        envoyes, echecs, restants = newsletter.envoyer_edition(edition, lot_max=lot)
        self.stdout.write(self.style.SUCCESS(
            f"« {edition.sujet} » ({edition.get_origine_display()}) : {envoyes} envoyé(s), {echecs} échec(s), {restants} restant(s)."
        ))
        if restants:
            self.stdout.write("La suite partira au prochain passage.")

    def simuler(self, lot):
        abonnes = AbonneNewsletter.objects.filter(statut="CONFIRME").count()
        en_cours = newsletter.editions_en_cours().first()
        if en_cours:
            self.stdout.write(f"Envoi à poursuivre ({en_cours.get_origine_display()}) : {en_cours.sujet}\n\n{en_cours.corps}\n")
        else:
            articles, offres = newsletter.publications_a_annoncer()
            if not articles and not offres:
                self.stdout.write(f"Rien à annoncer (publications datées du {newsletter.date_de_depart():%d/%m/%Y} ou après).")
                return
            elements = newsletter.elements_de(articles, offres)
            statut = "prêt à partir" if newsletter.pret_a_envoyer(articles, offres) else "en attente du délai de regroupement"
            self.stdout.write(f"Nouvelle édition ({statut}) :\n\n{newsletter.corps_texte(elements)}\n")
        self.stdout.write(self.style.SUCCESS(f"{abonnes} abonné(s) ; envoi limité à {lot} par passage."))
