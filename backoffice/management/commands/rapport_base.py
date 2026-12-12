"""Rapport de contrôle de la base: effectifs et points de vigilance, sans aucune donnée personnelle.

À lancer après une migration depuis l'ancienne base et après chaque déploiement important. Sort avec
le code 1 si un point bloquant est détecté (aucun compte SUPERADMIN, aucun mandat exploitable, etc.).
"""
from collections import Counter

from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Effectifs de la base et points de vigilance (sans donnée personnelle)."

    def handle(self, *args, **options):
        from accounts.models import User
        from cms.models import BoardMembership, Gallery, Mandat
        from courrier.models import EmailEnFile
        from memberships.models import Membership
        from roster.models import ConsultantProfile
        from tresorerie.models import Transaction
        from web_public.models import ParametresAssociation

        problemes, avertissements = [], []
        self.stdout.write("Comptes par rôle : " + ", ".join(f"{r or '?'}={n}" for r, n in sorted(Counter(User.objects.values_list("role", flat=True)).items())))
        self.stdout.write(f"Adhésions : {Membership.objects.count()} (valides : {Membership.objects.filter(statut='VALIDE').count()})")
        self.stdout.write(f"Consultants : {ConsultantProfile.objects.count()} (validés : {ConsultantProfile.objects.filter(statut='VALIDE').count()}, publiés : {ConsultantProfile.publies().count()})")
        self.stdout.write(f"Transactions : {Transaction.objects.count()} ; galeries publiées : {Gallery.objects.filter(publie=True).count()}/{Gallery.objects.count()}")
        self.stdout.write(f"File d'e-mails : {EmailEnFile.objects.filter(statut='EN_ATTENTE').count()} en attente, {EmailEnFile.objects.filter(statut='ECHEC').count()} en échec")

        fictifs = User.objects.filter(email__iendswith="@amee.com").count()
        if fictifs:
            avertissements.append(
                f"{fictifs} compte(s) en @amee.com (adresses de départ des seeds, pas celles des personnes ; ce domaine "
                "ne nous appartient pas) : demander la vraie adresse à chaque personne et la corriger dans le "
                "backoffice, ou désactiver le compte ; aucun e-mail ne doit lui être envoyé d'ici là"
            )

        if not User.objects.filter(acces_gestion__role="SUPERADMIN", acces_gestion__actif=True, is_active=True).exists() and not User.objects.filter(is_superuser=True, is_active=True).exists():
            problemes.append("aucun compte SUPERADMIN actif (python manage.py createsuperuser)")
        if User.objects.filter(role="CLIENT").exists():
            problemes.append("des comptes ont encore l'ancien rôle CLIENT (reprise_donnees_importees --appliquer)")
        if User.objects.filter(email_confirme_le__isnull=True, is_active=True).exclude(role="SUPERADMIN").exists():
            avertissements.append(f"{User.objects.filter(email_confirme_le__isnull=True, is_active=True).exclude(role='SUPERADMIN').count()} compte(s) à l'adresse non confirmée (normal pour les inscriptions en cours)")
        manquants = User.objects.filter(role__in=("MEMBER", "CONSULTANT"), id_membre_association__isnull=True, membership__statut="VALIDE").count()
        if manquants:
            problemes.append(f"{manquants} membre(s) valide(s) sans identifiant MEM (corriger_ids_membres, ou seed_members_be)")
        sans_id = ConsultantProfile.objects.filter(statut="VALIDE", id_consultant__isnull=True).count()
        if sans_id:
            problemes.append(f"{sans_id} consultant(s) validé(s) sans identifiant CON (reprise_donnees_importees --appliquer)")
        sans_profil = User.objects.filter(role="POURVOYEUR", pourvoyeur_profile__isnull=True).count()
        if sans_profil:
            problemes.append(f"{sans_profil} compte(s) pourvoyeur sans profil : leur espace plante (reprise_donnees_importees --appliquer)")
        if Transaction.objects.filter(operation__isnull=True).exists():
            problemes.append("des transactions ne sont rattachées à aucune opération (reprise_donnees_importees --appliquer)")
        mandat = Mandat.mandat_du_bureau()
        if mandat is None:
            avertissements.append("aucun mandat avec des membres : personne n'accède au back-office par mandat (seed_mandat, seed_board_roles, seed_board_membership)")
        else:
            self.stdout.write(f"Mandat du Bureau : « {mandat.nom} » ({BoardMembership.objects.filter(mandat=mandat).count()} membres)")
        from django.conf import settings
        if not settings.DEBUG and ("console" in settings.EMAIL_BACKEND or "locmem" in settings.EMAIL_BACKEND):
            avertissements.append("les e-mails ne partent pas (backend console/test en production) : aucune inscription ne peut aboutir")
        elif not settings.DEBUG and "smtp" in settings.EMAIL_BACKEND and not (settings.EMAIL_HOST and settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD):
            avertissements.append("SMTP incomplet (EMAIL_HOST, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD) : aucun e-mail ne peut partir, donc aucune inscription ne peut aboutir")
        if not ParametresAssociation.objects.exists():
            avertissements.append("paramètres du site pas encore créés (ils le seront à la première visite) : vérifier coordonnées et tarifs")

        for texte in avertissements:
            self.stdout.write(self.style.WARNING(f"Attention : {texte}"))
        for texte in problemes:
            self.stdout.write(self.style.ERROR(f"BLOQUANT : {texte}"))
        if problemes:
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS("Aucun point bloquant."))
