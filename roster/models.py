# roster/models.py
from django.db import models
from amee.fields import SecureFileField
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings
from django.utils import timezone

from portals.models import Notification
from django.urls import reverse

# =====================================================
# DOSSIER CONSULTANT AMEE (VALIDATION INTERNE)
# =====================================================

def generer_id_consultant(year=None):
    """CON-AAAA-NNN: un compteur par année, jamais réutilisé."""
    year = year or timezone.now().year
    dernier = (
        ConsultantProfile.objects.filter(id_consultant__startswith=f"CON-{year}-")
        .order_by("-id_consultant")
        .first()
    )
    numero = int(dernier.id_consultant.split("-")[-1]) + 1 if dernier else 1
    return f"CON-{year}-{numero:03d}"


class ConsultantProfile(models.Model):

    STATUT_CHOICES = (
        ("BROUILLON", "Brouillon"),
        ("SOUMIS", "Soumis"),
        ("VALIDE", "Validé"),
        ("REFUSE", "Refusé"),
    )

    STATUT_EMPLOI = (
        ("RECHERCHE", "Recherche active"),
        ("OUVERT", "Ouvert opportunités"),
        ("INDISPONIBLE", "Indisponible"),
    )

    SENIORITE = (
        ("JUNIOR", "Junior"),
        ("CONFIRME", "Confirmé"),
        ("SENIOR", "Senior"),
        ("EXPERT", "Expert"),
    )

 

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profil_roster"
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default="BROUILLON"
    )

  
    # ================= POSITIONNEMENT =================
    titre_professionnel = models.CharField(max_length=255)
    resume_public = models.TextField()

    niveau_seniorite = models.CharField(
        max_length=20,
        choices=SENIORITE,
        blank=True
    )



    # ================= EXPERTISE =================

    annees_experience_ees = models.PositiveIntegerField(null=True, blank=True)
    secteurs_experience = models.TextField(blank=True)

    langues = models.CharField(max_length=255, blank=True)
    
    domaines_expertise = models.CharField(max_length=500)
    experience_geographique = models.TextField(blank=True)
    certifications = models.TextField(blank=True)
    attestations = models.TextField(
        blank=True,
        help_text="Certifications Banque mondiale, IFC, ISO..."
    )



    # ================= DOCUMENTS =================

    cv_public = SecureFileField(
        private=True,
        upload_to="roster/public_cv/",
        null=True,
        blank=True
    )
    cv_document = SecureFileField(
        private=True,
        upload_to="roster/cv_evaluation/",
        null=True,
        blank=True
    )

    lien_cv = models.CharField(blank=True)
    lien_linkedin = models.CharField(blank=True)

    # ================= DISPONIBILITE =================

    statut_professionnel = models.CharField(
        max_length=20,
        choices=STATUT_EMPLOI,
        blank=True
    )

    # Acceptation du règlement du roster (case à cocher horodatée, pas de signature).
    reglement_accepte_le = models.DateTimeField(null=True, blank=True)

    # Identifiant lisible CON-AAAA-NNN, attribué à la première validation et jamais réutilisé.
    id_consultant = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)

    # Publication facultative sur le site public: nom, prénom et photo visibles de tous.
    # Non cochée par défaut, modifiable à tout moment sans revalidation.
    publication_publique = models.BooleanField(default=False)
    publication_acceptee_le = models.DateTimeField(null=True, blank=True)

    # « Recommandé par l'AMEE »: désigné à la main par le Bureau (aucun calcul automatique).
    recommande_amee = models.BooleanField(default=False)
    recommande_le = models.DateTimeField(null=True, blank=True)

    mis_a_jour_le = models.DateTimeField(auto_now=True)


    # ==========================
    # VALIDATION BUREAU
    # ==========================

    eligibilite_validee = models.BooleanField(default=False)

    notes_interne_bureau = models.TextField(blank=True)

    valide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="consultants_valides"
    )

    date_validation = models.DateTimeField(null=True, blank=True)

    motif_refus = models.TextField(null=True, blank=True)
    motif_reexamen = models.TextField(null=True, blank=True)

    est_disponible = models.BooleanField(default=True)

    cree_le = models.DateTimeField(auto_now_add=True)

    # ==========================
    # VALIDATION METIER
    # ==========================
 

    # ==========================
    # ETAT ACTIF
    # ==========================

    @property
    def est_actif_roster(self):

        if self.statut != "VALIDE":
            return False

        if not self.est_disponible:
            return False

        if not hasattr(self.user, "membership"):
            return False

        if not self.user.membership.est_actif:
            return False

        if self.user.statut_qualite in ["BANNI", "SUSPENDU"]:
            return False

        return True

    def __str__(self):
        return f"{self.user.email} - {self.statut}"

    @classmethod
    def publies(cls):
        """Profils affichables dans le roster: validés, disponibles, adhésion active, sans sanction."""
        return cls.objects.filter(
            statut="VALIDE",
            est_disponible=True,
            user__membership__date_expiration__gte=timezone.now().date(),
            user__membership__statut="VALIDE",
        ).exclude(user__statut_qualite__in=["BANNI", "SUSPENDU"])
    


    def blocages_paiement(self):
        """Ce que la trésorerie n'a pas encore enregistré pour ce candidat (liste vide = en règle)."""
        manques = []
        if not self.user.id_membre_association:
            manques.append("Les frais d'adhésion ne sont pas enregistrés par la trésorerie.")
        membership = getattr(self.user, "membership", None)
        if not membership or not membership.est_membre_actif:
            manques.append("La cotisation n'est pas à jour (aucune adhésion active enregistrée).")
        return manques

    def valider(self, validateur):

        manques = self.blocages_paiement()
        if manques:
            raise ValidationError(manques)

        ancien = self.statut

        self.statut = "VALIDE"
        self.valide_par = validateur
        self.date_validation = timezone.now()
        if not self.id_consultant:
            self.id_consultant = generer_id_consultant()
        self.save()
        Notification.objects.create(
            user=self.user,
            type="ROSTER_VALIDE",
            message="Votre profil expert a été validé.",
            url=reverse("member_profile")
        )


        user = self.user
        if user.role != "CONSULTANT":
            user.role = "CONSULTANT"
            user.save(update_fields=["role"])

        # historique décision
        RosterDecisionHistory.objects.create(
            profil=self,
            ancien_statut=ancien,
            nouveau_statut="VALIDE",
            decision_par=validateur
        )

    def definir_publication(self, publie, enregistrer=True):
        """Choix du consultant: nom, prénom et photo visibles (ou non) sur le site public."""
        publie = bool(publie)
        if publie and not self.publication_publique:
            self.publication_acceptee_le = timezone.now()
        elif not publie:
            self.publication_acceptee_le = None
        self.publication_publique = publie
        if enregistrer:
            self.save(update_fields=["publication_publique", "publication_acceptee_le"])

    def definir_recommandation(self, recommande):
        """Marque ou retire « Recommandé par l'AMEE » (décision du Bureau)."""
        self.recommande_amee = bool(recommande)
        self.recommande_le = timezone.now() if recommande else None
        self.save(update_fields=["recommande_amee", "recommande_le"])

    def refuser(self, validateur, motif=None):

        ancien = self.statut

        self.statut = "REFUSE"
        self.valide_par = validateur
        self.date_validation = timezone.now()
        self.motif_refus = motif
        self.save()
        Notification.objects.create(
            user=self.user,
            type="ROSTER_REFUSE",
            message="Votre demande d'inscription au roster a été refusée.",
            url=reverse("roster_profile")
        )
        RosterDecisionHistory.objects.create(
            profil=self,
            ancien_statut=ancien,
            nouveau_statut="REFUSE",
            motif=motif,
            decision_par=validateur
        )

    def demander_reexamen(self, demandeur, motif):
    
        if self.statut != "REFUSE":
            raise ValueError("Réexamen non autorisé.")
    
        ancien = self.statut
    
        self.statut = "SOUMIS"
        self.motif_reexamen = motif
        self.motif_refus = None
        self.save()
    
        RosterDecisionHistory.objects.create(
            profil=self,
            ancien_statut=ancien,
            nouveau_statut="SOUMIS",
            motif=motif,
            decision_par=demandeur
        )
    
    def __str__(self):
        return f"#{self.id}  - {self.user.email} - {self.statut}"


class RosterDecisionHistory(models.Model):

    profil = models.ForeignKey(
        "ConsultantProfile",
        on_delete=models.CASCADE,
        related_name="historique"
    )

    ancien_statut = models.CharField(max_length=20)
    nouveau_statut = models.CharField(max_length=20)

    motif = models.TextField(blank=True, null=True)

    decision_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        on_delete=models.SET_NULL
    )

    cree_le = models.DateTimeField(auto_now_add=True)