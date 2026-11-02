"""Envoie la lettre d'information aux abonnés confirmés.

Compose une édition à partir des articles et offres publics publiés depuis la dernière édition
(rien de nouveau, rien n'est envoyé). Un envoi interrompu ou limité par --lot reprend au prochain
passage, sans doubler personne. À planifier (voir docs/deploy.md).
"""
from django.conf import settings
from django.core.management.base import BaseCommand

from web_public import newsletter


class Command(BaseCommand):
    help = "Envoie la lettre d'information aux abonnés confirmés."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Montre l'édition et les destinataires, sans rien envoyer.")
        parser.add_argument("--lot", type=int, default=settings.NEWSLETTER_LOT_MAX,
                            help="Nombre maximum d'envois par passage (limite de l'hébergeur).")
        parser.add_argument("--sujet", help="Objet de l'email (sinon: date du jour).")

    def handle(self, *args, dry_run=False, lot=None, sujet=None, **options):
        if dry_run:
            from web_public.models import EditionNewsletter
            from django.utils import timezone

            en_cours = EditionNewsletter.objects.filter(terminee_le__isnull=True).first()
            derniere = EditionNewsletter.objects.first()
            debut = (en_cours or derniere).cree_le if (en_cours or derniere) else timezone.now() - newsletter.FENETRE_PREMIERE_EDITION
            if en_cours:
                self.stdout.write(f"Édition en cours à reprendre: {en_cours.sujet}\n\n{en_cours.corps}\n")
                edition = en_cours
            else:
                articles, offres = newsletter.contenu_depuis(debut)
                if not articles and not offres:
                    self.stdout.write("Rien de nouveau depuis la dernière édition: aucun envoi.")
                    return
                self.stdout.write(f"Nouvelle édition:\n\n{newsletter.corps_edition(articles, offres)}\n")
                edition = None
            from web_public.models import AbonneNewsletter

            n = AbonneNewsletter.objects.filter(statut="CONFIRME").count()
            self.stdout.write(self.style.SUCCESS(f"{n} abonné(s) confirmé(s); envoi limité à {lot} par passage."))
            return

        edition = newsletter.preparer_edition(sujet)
        if edition is None:
            self.stdout.write("Rien de nouveau depuis la dernière édition: aucun envoi.")
            return

        envoyes, echecs, restants = newsletter.envoyer_edition(edition, lot_max=lot)
        self.stdout.write(self.style.SUCCESS(f"{envoyes} envoyé(s), {echecs} échec(s), {restants} restant(s)."))
        if restants:
            self.stdout.write("L'envoi reprendra au prochain passage.")
