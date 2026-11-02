"""Attribue un identifiant membre (MEM-AAAA-NNN) aux membres qui n'en ont pas.

Sont concernés les comptes sans identifiant qui ont une adhésion payée (transaction
d'adhésion validée), une adhésion validée ou le rôle MEMBER / CONSULTANT. Les candidats
en attente n'en reçoivent pas: l'identifiant naît de l'enregistrement du paiement.

L'année de l'identifiant est celle de l'adhésion (paiement, sinon activation, sinon création
du compte). Les numéros se suivent par année, dans l'ordre des dates. Aucun identifiant
existant n'est modifié, aucun email n'est envoyé.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction as db_transaction
from django.db.models import Q

from tresorerie.models import Transaction
from tresorerie.services import generate_member_id

User = get_user_model()


def _date_adhesion(user):
    paiement = (
        Transaction.objects.filter(membre=user, categorie="ADHESION", statut="VALIDEE", est_ajustement=False)
        .order_by("date_transaction")
        .first()
    )
    if paiement:
        return paiement.date_transaction
    membership = getattr(user, "membership", None)
    if membership and membership.date_activation:
        return membership.date_activation
    return user.date_joined.date()


class Command(BaseCommand):
    help = "Attribue un identifiant MEM-AAAA-NNN aux membres qui n'en ont pas."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Affiche ce qui serait attribué, sans rien écrire.")

    def handle(self, *args, dry_run=False, **options):
        candidats = (
            User.objects.filter(Q(id_membre_association__isnull=True) | Q(id_membre_association=""))
            .filter(
                Q(transactions__categorie="ADHESION", transactions__statut="VALIDEE")
                | Q(membership__statut="VALIDE")
                | Q(role__in=["MEMBER", "CONSULTANT"])
            )
            .distinct()
        )

        a_traiter = sorted(((_date_adhesion(u), u.pk, u) for u in candidats), key=lambda t: (t[0], t[1]))

        if not a_traiter:
            self.stdout.write(self.style.SUCCESS("Tous les membres ont déjà un identifiant."))
            return

        with db_transaction.atomic():
            for date, _, user in a_traiter:
                numero = generate_member_id(year=date.year)
                self.stdout.write(f"{user.email}: {numero}")
                if not dry_run:
                    user.id_membre_association = numero
                    user.save(update_fields=["id_membre_association"])
            if dry_run:
                db_transaction.set_rollback(True)

        verbe = "à attribuer" if dry_run else "attribué(s)"
        self.stdout.write(self.style.SUCCESS(f"{len(a_traiter)} identifiant(s) {verbe}."))
