# roster/models.py
from django.db import models
from django.db import transaction
from amee.fields import SecureFileField
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError

from portals.models import Notification
from roster import eligibilite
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

    # ================= ELIGIBILITE =================
    # Données du formulaire d'intégration (cahier des charges): diplômes et années d'expérience.
    # Ce sont des champs roster: les modifier remet un profil validé en validation.
    DIPLOME_NIVEAU = (
        ("LICENCE", "Licence"),
        ("MASTER", "Master"),
        ("DOCTORAT", "Doctorat"),
        ("AUTRE", "Autre"),
    )

    ELIGIBILITE_DECISION = (
        ("NON_EVALUEE", "Non évaluée"),
        ("ELIGIBLE_OPTION1", "Éligible, option 1"),
        ("ELIGIBLE_OPTION2", "Éligible, option 2 (après le Conseil)"),
        ("SOUMIS_CONSEIL", "Soumis au Conseil"),
        ("NON_ELIGIBLE", "Non éligible"),
    )

    diplome_principal_niveau = models.CharField(max_length=20, choices=DIPLOME_NIVEAU, blank=True)
    diplome_principal_intitule = models.CharField(
        "Domaine du diplôme principal", max_length=255, blank=True)
    diplome_principal_environnement = models.BooleanField(
        "Ce diplôme est en environnement, social ou domaine connexe", default=False)
    annee_diplome_principal = models.PositiveSmallIntegerField(null=True, blank=True)
    autre_diplome_pertinent = models.CharField(max_length=255, blank=True)
    annee_autre_diplome = models.PositiveSmallIntegerField(null=True, blank=True)

    eligibilite_decision = models.CharField(
        max_length=20, choices=ELIGIBILITE_DECISION, default="NON_EVALUEE")
    eligibilite_decidee_le = models.DateTimeField(null=True, blank=True)
    eligibilite_decidee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="eligibilites_decidees",
    )

    # ================= STRUCTURE D'INSCRIPTION (cahier des charges) =================
    # Langues avec niveau CECRL: {"fr": "MATERNELLE", "en": "B2", "autre": "B1"}.
    # `langues` (texte) en est la version lisible, régénérée à l'enregistrement.
    langues_niveaux = models.JSONField(default=dict, blank=True)
    langue_autre_nom = models.CharField(max_length=60, blank=True)

    # Mots-clés d'expertise standardisés (codes de `roster/referentiel.py`) et domaines hors liste.
    # `domaines_expertise` (texte) en est la version lisible.
    mots_cles = models.JSONField(default=list, blank=True)
    domaines_autres = models.CharField(max_length=255, blank=True)

    # Contacts professionnels (indicatif pays obligatoire pour le téléphone). Partagés seulement
    # si le consultant accepte une demande de mise en contact.
    email_professionnel = models.EmailField(blank=True)
    telephone_professionnel = models.CharField(max_length=20, blank=True)

    # ================= DISPONIBILITE =================

    statut_professionnel = models.CharField(
        max_length=20,
        choices=STATUT_EMPLOI,
        blank=True
    )

    # Acceptation du règlement du roster (case à cocher horodatée, pas de signature).
    reglement_accepte_le = models.DateTimeField(null=True, blank=True)
    reglement_version_acceptee = models.CharField(max_length=32, blank=True)

    # Identifiant lisible CON-AAAA-NNN, attribué à la première validation et jamais réutilisé.
    id_consultant = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)

    # Visibilité facultative pour les pourvoyeurs connectés : nom, prénom et photo.
    # Non cochée par défaut, modifiable à tout moment sans revalidation.
    publication_publique = models.BooleanField(default=False)
    publication_acceptee_le = models.DateTimeField(null=True, blank=True)

    # Rappels périodiques: le consultant confirme que son profil est à jour (ou le modifie).
    profil_verifie_le = models.DateTimeField(null=True, blank=True)
    dernier_rappel_le = models.DateTimeField(null=True, blank=True)
    nb_rappels = models.PositiveSmallIntegerField(default=0)

    # « Recommandé par l'AMEE »: désigné à la main par le Bureau (aucun calcul automatique).
    recommande_amee = models.BooleanField(default=False)
    recommande_le = models.DateTimeField(null=True, blank=True)

    mis_a_jour_le = models.DateTimeField(auto_now=True)


    # ==========================
    # VALIDATION BUREAU
    # ==========================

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
    motif_reexamen_eligibilite = models.TextField(blank=True)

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

        if not self.user.membership.est_membre_actif:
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
            user__is_active=True,
            user__is_active_account=True,
            user__membership__date_expiration__gte=timezone.now().date(),
            user__membership__statut="VALIDE",
        ).exclude(user__statut_qualite__in=["BANNI", "SUSPENDU"])
    


    @property
    def evaluation_eligibilite(self):
        """Aide à la décision du Bureau: ce que donnent les règles du cahier des charges."""
        return eligibilite.evaluer(
            self.diplome_principal_niveau,
            self.diplome_principal_environnement,
            self.annees_experience_ees,
        )

    @property
    def eligibilite_validee(self):
        """Compatibilité d'affichage: l'éligibilité validée découle de la décision."""
        return self.eligibilite_decision in ("ELIGIBLE_OPTION1", "ELIGIBLE_OPTION2")

    @property
    def choix_decision_eligibilite(self):
        choix = dict(self.ELIGIBILITE_DECISION)
        if self.eligibilite_decision == "NON_EVALUEE":
            codes = ("ELIGIBLE_OPTION1", "SOUMIS_CONSEIL", "NON_ELIGIBLE")
        elif self.eligibilite_decision == "SOUMIS_CONSEIL":
            codes = ("ELIGIBLE_OPTION2", "NON_ELIGIBLE")
        else:
            codes = ()
        return [(code, choix[code]) for code in codes]

    @transaction.atomic
    def decider_eligibilite(
        self, decision, par, commentaire="", *, date_decision=None, auteur_decision=""
    ):
        """Enregistre une décision selon le cycle d'éligibilité et garde son auteur/date/motif.

        Après `SOUMIS_CONSEIL`, seul un résultat du Conseil est recevable. `par` est
        l'utilisateur habilité qui consigne la décision; `auteur_decision` nomme l'auteur
        collectif ou la résolution du Conseil.
        """
        decisions = dict(self.ELIGIBILITE_DECISION)
        if decision not in decisions or decision == "NON_EVALUEE":
            raise ValidationError("Décision d'éligibilité inconnue.")
        if not par:
            raise ValidationError("L'auteur de l'enregistrement de la décision est obligatoire.")

        ancienne = self.eligibilite_decision
        if decision == ancienne:
            raise ValidationError("Cette décision est déjà enregistrée.")
        organe = "CONSEIL" if ancienne == "SOUMIS_CONSEIL" else "BUREAU"
        if decision == "ELIGIBLE_OPTION2" and organe != "CONSEIL":
            raise ValidationError("L'option 2 doit suivre une décision de soumission au Conseil.")
        if ancienne == "SOUMIS_CONSEIL" and decision not in ("ELIGIBLE_OPTION2", "NON_ELIGIBLE"):
            raise ValidationError("Le Conseil doit rendre une décision d'éligibilité.")
        if decision in ("NON_ELIGIBLE", "SOUMIS_CONSEIL") and not commentaire.strip():
            raise ValidationError("Un motif est obligatoire pour cette décision.")
        if organe == "CONSEIL":
            if not date_decision:
                raise ValidationError("La date de la décision du Conseil est obligatoire.")
            if date_decision > timezone.localdate():
                raise ValidationError("La date de décision du Conseil ne peut pas être future.")
            if not auteur_decision.strip():
                raise ValidationError("L'auteur ou la résolution du Conseil est obligatoire.")
            if not commentaire.strip():
                raise ValidationError("Le motif de la décision du Conseil est obligatoire.")
        else:
            date_decision = timezone.localdate()
            auteur_decision = ""

        from workflow.transitions import transition_status
        transition_status(
            self, decision, actor=par, reason=commentaire.strip() or "Décision d'éligibilité",
            field_name="eligibilite_decision",
        )
        self.eligibilite_decidee_le = timezone.now()
        self.eligibilite_decidee_par = par
        self.motif_reexamen_eligibilite = ""
        self.save(update_fields=[
            "eligibilite_decidee_le", "eligibilite_decidee_par",
            "motif_reexamen_eligibilite",
        ])

        DecisionEligibilite.objects.create(
            profil=self, decision=decision, commentaire=commentaire.strip(), decide_par=par,
            evaluation=self.evaluation_eligibilite.resultat,
            organe_decision=organe,
            date_decision=date_decision or timezone.localdate(),
            auteur_decision=auteur_decision.strip(),
        )

        if decision == "NON_ELIGIBLE" and self.statut in ("SOUMIS", "BROUILLON"):
            self.refuser(validateur=par, motif=commentaire.strip())

    @transaction.atomic
    def reinitialiser_eligibilite(self, motif, par):
        """Réouvre l'évaluation après modification des pièces, sans effacer l'historique."""
        motif = (motif or "").strip()
        if not motif:
            raise ValidationError("Le motif de réévaluation est obligatoire.")
        if self.eligibilite_decision == "NON_EVALUEE":
            return False

        from workflow.transitions import transition_status
        transition_status(
            self, "NON_EVALUEE", actor=par, reason=motif,
            field_name="eligibilite_decision",
        )
        self.eligibilite_decidee_le = None
        self.eligibilite_decidee_par = None
        self.motif_reexamen_eligibilite = motif
        self.save(update_fields=[
            "eligibilite_decidee_le", "eligibilite_decidee_par",
            "motif_reexamen_eligibilite",
        ])
        DecisionEligibilite.objects.create(
            profil=self, decision="NON_EVALUEE", commentaire=motif,
            evaluation=self.evaluation_eligibilite.resultat,
            organe_decision="CONSULTANT", decide_par=par,
        )
        return True

    def blocages_eligibilite(self):
        if self.eligibilite_decision in ("ELIGIBLE_OPTION1", "ELIGIBLE_OPTION2"):
            return []
        if self.eligibilite_decision == "SOUMIS_CONSEIL":
            return ["Le dossier est soumis au Conseil: enregistrez sa décision d'éligibilité."]
        if self.eligibilite_decision == "NON_ELIGIBLE":
            return ["Le dossier a été jugé non éligible."]
        return ["L'éligibilité n'a pas encore été décidée (option 1, option 2 ou non éligible)."]

    def blocages(self):
        """Tout ce qui empêche la validation: éligibilité puis paiement."""
        return self.blocages_eligibilite() + self.blocages_paiement()

    def blocages_paiement(self):
        """Ce que la trésorerie n'a pas encore enregistré pour ce candidat (liste vide = en règle)."""
        manques = []
        if not self.user.id_membre_association:
            manques.append("Les frais d'adhésion ne sont pas enregistrés par la trésorerie.")
        membership = getattr(self.user, "membership", None)
        if not membership or not membership.est_membre_actif:
            manques.append("La cotisation n'est pas à jour (aucune adhésion active enregistrée).")
        return manques

    @transaction.atomic
    def valider(self, validateur):

        manques = self.blocages()
        if manques:
            raise ValidationError(manques)

        ancien = self.statut
        from workflow.transitions import transition_status
        transition_status(self, "VALIDE", actor=validateur, reason="Validation du profil consultant")
        self.valide_par = validateur
        self.date_validation = timezone.now()
        self.profil_verifie_le = self.date_validation
        self.nb_rappels = 0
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

    def confirmer_a_jour(self):
        """Le consultant a vérifié (ou modifié) son profil: le compte à rebours des rappels repart."""
        self.profil_verifie_le = timezone.now()
        self.nb_rappels = 0
        self.dernier_rappel_le = None
        self.save(update_fields=["profil_verifie_le", "nb_rappels", "dernier_rappel_le"])

    @property
    def derniere_verification(self):
        return self.profil_verifie_le or self.date_validation

    def definir_publication(self, publie, enregistrer=True):
        """Choix du consultant : identité visible ou non des pourvoyeurs connectés."""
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

    @transaction.atomic
    def refuser(self, validateur, motif=None):

        ancien = self.statut
        from workflow.transitions import transition_status
        transition_status(self, "REFUSE", actor=validateur, reason=motif or "Refus du profil consultant")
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

    @transaction.atomic
    def demander_reexamen(self, demandeur, motif):
    
        if self.statut != "REFUSE":
            raise ValueError("Réexamen non autorisé.")
    
        ancien = self.statut
        from workflow.transitions import transition_status
        transition_status(self, "SOUMIS", actor=demandeur, reason="Demande de réexamen")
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

class DecisionEligibilite(models.Model):
    """Historique des décisions d'éligibilité (la dernière fait foi, les autres restent consultables)."""

    profil = models.ForeignKey(
        "ConsultantProfile", on_delete=models.CASCADE, related_name="decisions_eligibilite"
    )
    decision = models.CharField(max_length=20, choices=ConsultantProfile.ELIGIBILITE_DECISION)
    commentaire = models.TextField(blank=True)
    ORGANE_CHOICES = (
        ("BUREAU", "Bureau"),
        ("CONSEIL", "Conseil"),
        ("CONSULTANT", "Réévaluation demandée par le consultant"),
    )
    organe_decision = models.CharField(max_length=20, choices=ORGANE_CHOICES, default="BUREAU")
    date_decision = models.DateField(null=True, blank=True)
    auteur_decision = models.CharField(max_length=255, blank=True)
    evaluation = models.CharField(
        max_length=20, blank=True,
        help_text="Résultat du calcul automatique au moment de la décision.",
    )
    decide_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+"
    )
    decide_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-decide_le", "-pk"]
