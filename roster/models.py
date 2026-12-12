# roster/models.py
from django.db import models
from django.db import transaction
from amee.fields import SecureFileField
from django.conf import settings
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

from portals.models import Notification
from roster import eligibilite
from django.urls import reverse


_CATALOGUE_CODE_VALIDATOR = RegexValidator(
    regex=r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$",
    message="Utilisez un code stable en minuscules, chiffres, tirets ou soulignés.",
)


def _snapshot_instance(instance):
    """Capture l’état métier des champs concrets pour le journal de données."""
    snapshot = {}
    for field in instance._meta.concrete_fields:
        value = getattr(instance, field.attname)
        if hasattr(value, "name") and not isinstance(value, str):
            value = value.name
        elif hasattr(value, "isoformat"):
            value = value.isoformat()
        elif value is not None and not isinstance(value, (str, int, float, bool, list, dict)):
            value = str(value)
        snapshot[field.name] = value
    if instance.pk:
        for field in instance._meta.many_to_many:
            snapshot[field.name] = list(getattr(instance, field.name).order_by("pk").values_list("pk", flat=True))
    return snapshot


def _lignes_libres(valeur):
    lignes = [" ".join(ligne.split()) for ligne in (valeur or "").splitlines()]
    return [ligne for ligne in lignes if ligne]


class ProfileDataHistory(models.Model):
    EVENT_CHOICES = (
        ("CREATION_CATALOGUE", "Création d’un terme"),
        ("MODIFICATION_CATALOGUE", "Modification d’un terme"),
        ("CREATION_DECLARATION", "Création d’une déclaration consultant"),
        ("MODIFICATION_DECLARATION", "Modification d’une déclaration consultant"),
        ("REVUE_DECLARATION", "Revue d’une déclaration consultant"),
        ("DECISION_PROPOSITION", "Décision sur une proposition de terme"),
        ("MODIFICATION_PROFIL", "Modification du profil consultant"),
    )

    content_type = models.ForeignKey(ContentType, on_delete=models.PROTECT)
    object_id = models.PositiveBigIntegerField()
    cible = GenericForeignKey("content_type", "object_id")
    evenement = models.CharField(max_length=24, choices=EVENT_CHOICES)
    etat_avant = models.JSONField(default=dict, blank=True)
    etat_apres = models.JSONField(default=dict)
    acteur = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="historique_donnees_profil",
    )
    motif = models.TextField(blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-cree_le", "-pk")
        indexes = [
            models.Index(fields=("content_type", "object_id", "cree_le"), name="profile_data_hist_idx"),
        ]

    @classmethod
    def enregistrer(cls, cible, evenement, acteur=None, motif="", etat_avant=None):
        return cls.objects.create(
            content_type=ContentType.objects.get_for_model(cible, for_concrete_model=False),
            object_id=cible.pk,
            evenement=evenement,
            etat_avant=etat_avant or {},
            etat_apres=_snapshot_instance(cible),
            acteur=acteur,
            motif=motif,
        )


class CatalogTerm(models.Model):
    """Base des référentiels versionnés utilisés pour décrire et rechercher les profils."""

    code = models.CharField(max_length=80, unique=True, validators=[_CATALOGUE_CODE_VALIDATOR])
    libelle = models.CharField(max_length=160)
    definition = models.TextField(blank=True)
    synonymes = models.JSONField(default=list, blank=True)
    version = models.PositiveSmallIntegerField(default=1)
    est_actif = models.BooleanField(default=True)
    ordre = models.PositiveSmallIntegerField(default=0)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True
        ordering = ("ordre", "libelle")

    CHAMPS_VERSIONNES = ("libelle", "definition", "synonymes", "est_actif")

    def clean(self):
        super().clean()
        if not isinstance(self.synonymes, list) or any(not isinstance(value, str) for value in self.synonymes):
            raise ValidationError({"synonymes": "Les synonymes doivent être une liste de termes."})
        if self.pk:
            precedent = type(self).objects.filter(pk=self.pk).first()
            if precedent and precedent.code != self.code:
                raise ValidationError({"code": "Un code de référentiel est stable et ne peut pas être modifié."})
            if precedent:
                champs_versionnes = list(self.CHAMPS_VERSIONNES)
                for champ in ("parent_id", "type_zone", "code_standard"):
                    if hasattr(self, champ):
                        champs_versionnes.append(champ)
                modifies = any(getattr(precedent, champ) != getattr(self, champ) for champ in champs_versionnes)
                version_attendue = precedent.version + 1 if modifies else precedent.version
                if self.version != version_attendue:
                    raise ValidationError({
                        "version": f"La version doit être {version_attendue} pour refléter ce changement."
                    })

    def __str__(self):
        return self.libelle


class Expertise(CatalogTerm):
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sous_expertises"
    )

    def clean(self):
        super().clean()
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "Une expertise ne peut pas être son propre parent."})


class SecteurActivite(CatalogTerm):
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="sous_secteurs"
    )

    def clean(self):
        super().clean()
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "Un secteur ne peut pas être son propre parent."})


class Langue(CatalogTerm):
    code = models.CharField(max_length=20, unique=True, validators=[_CATALOGUE_CODE_VALIDATOR])


class ZoneGeographique(CatalogTerm):
    TYPE_CHOICES = (
        ("PAYS", "Pays"),
        ("REGION", "Région"),
        ("ZONE", "Zone géographique"),
    )

    type_zone = models.CharField(max_length=10, choices=TYPE_CHOICES)
    code_standard = models.CharField(max_length=16, blank=True)
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.PROTECT, related_name="zones_enfants"
    )
    CHAMPS_VERSIONNES = CatalogTerm.CHAMPS_VERSIONNES + ("type_zone", "code_standard")

    def clean(self):
        super().clean()
        if self.pk and self.parent_id == self.pk:
            raise ValidationError({"parent": "Une zone ne peut pas être son propre parent."})
        if self.type_zone == "PAYS" and self.parent_id:
            raise ValidationError({"parent": "Un pays ne peut pas dépendre d’une autre zone."})


class Certification(CatalogTerm):
    """Certification ou qualification courante, à plat : elle n'est liée à aucun domaine d'expertise.

    Elle fait partie de la panoplie du consultant quel que soit son domaine (docs/conception/candidature-consultant.md).
    Ce qui manque à la liste s'écrit en « Autre » sur la ligne du consultant et se lit dans l'écran de gestion.
    """

    organisme = models.CharField(max_length=160, blank=True)
    CHAMPS_VERSIONNES = CatalogTerm.CHAMPS_VERSIONNES + ("organisme",)


class CatalogProposal(models.Model):
    TYPE_CHOICES = (
        ("EXPERTISE", "Expertise"),
        ("SECTEUR", "Secteur d’activité"),
        ("LANGUE", "Langue"),
        ("GEOGRAPHIE", "Zone géographique"),
    )
    STATUT_CHOICES = (
        ("A_EXAMINER", "À examiner"),
        ("ACCEPTEE", "Acceptée"),
        ("REFUSEE", "Refusée"),
        ("FUSIONNEE", "Fusionnée avec une entrée existante"),
    )

    type_terme = models.CharField(max_length=16, choices=TYPE_CHOICES)
    libelle_propose = models.CharField(max_length=160)
    definition_proposee = models.TextField(blank=True)
    justification = models.TextField(blank=True)
    statut = models.CharField(max_length=16, choices=STATUT_CHOICES, default="A_EXAMINER")
    propose_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="propositions_catalogue"
    )
    examine_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="propositions_catalogue_examinees",
    )
    examine_le = models.DateTimeField(null=True, blank=True)
    commentaire_examen = models.TextField(blank=True)
    cible_content_type = models.ForeignKey(ContentType, null=True, blank=True, on_delete=models.PROTECT)
    cible_object_id = models.PositiveBigIntegerField(null=True, blank=True)
    cible = GenericForeignKey("cible_content_type", "cible_object_id")
    cree_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("statut", "cree_le")

    def clean(self):
        super().clean()
        if self.statut in {"ACCEPTEE", "FUSIONNEE"} and not (
            self.cible_content_type_id and self.cible_object_id
        ):
            raise ValidationError({"cible": "Une proposition acceptée ou fusionnée doit pointer vers un terme."})
        modeles_attendus = {
            "EXPERTISE": "expertise",
            "SECTEUR": "secteuractivite",
            "LANGUE": "langue",
            "GEOGRAPHIE": "zonegeographique",
        }
        if self.cible_content_type_id and self.type_terme in modeles_attendus:
            if self.cible_content_type.model != modeles_attendus[self.type_terme]:
                raise ValidationError({"cible": "Le terme cible doit appartenir au type proposé."})
        if self.statut in {"ACCEPTEE", "REFUSEE", "FUSIONNEE"} and not (self.examine_par_id and self.examine_le):
            raise ValidationError("Une proposition traitée doit conserver l’examinateur et la date d’examen.")

    @transaction.atomic
    def examiner(self, statut, par, commentaire="", cible=None):
        """Décide une seule fois sur une proposition et journalise l’auteur et la cible."""
        if not par:
            raise ValidationError("L’examinateur doit être identifié.")
        if statut not in {"ACCEPTEE", "REFUSEE", "FUSIONNEE"}:
            raise ValidationError("Décision de catalogue inconnue.")
        if not commentaire.strip():
            raise ValidationError("Un motif est obligatoire pour toute décision de catalogue.")

        verrouillee = type(self).objects.select_for_update().get(pk=self.pk)
        if verrouillee.statut != "A_EXAMINER":
            raise ValidationError("Cette proposition a déjà été traitée.")

        types_attendus = {
            "EXPERTISE": Expertise,
            "SECTEUR": SecteurActivite,
            "LANGUE": Langue,
            "GEOGRAPHIE": ZoneGeographique,
        }
        modele_cible = types_attendus[verrouillee.type_terme]
        if statut in {"ACCEPTEE", "FUSIONNEE"}:
            if not isinstance(cible, modele_cible) or not cible.pk:
                raise ValidationError("La décision doit référencer un terme du même type.")

        avant = _snapshot_instance(verrouillee)
        verrouillee.statut = statut
        verrouillee.examine_par = par
        verrouillee.examine_le = timezone.now()
        verrouillee.commentaire_examen = commentaire.strip()
        if cible is not None:
            verrouillee.cible_content_type = ContentType.objects.get_for_model(cible, for_concrete_model=False)
            verrouillee.cible_object_id = cible.pk
        verrouillee.save(update_fields=[
            "statut", "examine_par", "examine_le", "commentaire_examen",
            "cible_content_type", "cible_object_id",
        ])
        ProfileDataHistory.enregistrer(
            verrouillee, "DECISION_PROPOSITION", acteur=par,
            motif=commentaire.strip(), etat_avant=avant,
        )
        self.refresh_from_db()
        return self


class ConsultantDeclarationMixin(models.Model):
    """Provenance et retrait réversible; aucune revue individuelle n’est requise."""
    ETAT_DECLARATION = (("ACTIF", "Actif"), ("RETIRE", "Retiré par le consultant"))
    ORIGINE_CHOICES = (
        ("CONSULTANT", "Déclaré par le consultant"),
        ("BUREAU", "Saisi par le Bureau"),
        ("IMPORT", "Repris depuis les données existantes"),
    )

    origine = models.CharField(max_length=12, choices=ORIGINE_CHOICES, default="CONSULTANT")
    declare_le = models.DateTimeField(default=timezone.now)
    declare_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    # Sert uniquement à distinguer une déclaration active d’une ligne retirée.
    statut_declaration = models.CharField(max_length=16, choices=ETAT_DECLARATION, default="ACTIF")

    class Meta:
        abstract = True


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
    secteurs_autres = models.TextField(blank=True, help_text="Secteurs absents du catalogue, un par ligne.")

    langues = models.CharField(max_length=255, blank=True)
    
    domaines_expertise = models.CharField(max_length=500)
    experience_geographique = models.TextField(blank=True)
    zones_autres = models.TextField(blank=True, help_text="Pays, régions ou zones absents du catalogue, un par ligne.")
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
    # Données déclarées lors de la validation initiale; un changement ultérieur
    # ne suspend pas automatiquement le profil. Le Bureau peut demander un réexamen.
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
    # si le consultant accepte une demande de mise en relation.
    email_professionnel = models.EmailField(blank=True)
    telephone_professionnel = models.CharField(max_length=20, blank=True)

    # ================= DISPONIBILITE =================

    statut_professionnel = models.CharField(
        max_length=20,
        choices=STATUT_EMPLOI,
        blank=True
    )

    # L'acceptation du règlement du roster (case à cocher horodatée, pas de signature) est dans la table
    # `accounts.Consentement` (type REGLEMENT_ROSTER) : voir `dernier_reglement`, `accepter_reglement`.

    # Identifiant lisible CON-AAAA-NNN, attribué à la première validation et jamais réutilisé.
    id_consultant = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)

    # Visibilité facultative pour les pourvoyeurs connectés : nom, prénom et photo.
    # Non cochée par défaut, modifiable à tout moment sans revalidation.

    # Traçabilité des modifications depuis la validation; aucun rappel ou réexamen automatique.
    profil_modifie_le = models.DateTimeField(null=True, blank=True)
    profil_modifie_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="profils_consultant_modifies",
    )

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

    def dernier_reglement(self):
        from accounts.visibilite import dernier_consentement
        return dernier_consentement(self.user, "REGLEMENT_ROSTER") if self.user_id else None

    @property
    def reglement_accepte_le(self):
        c = self.dernier_reglement()
        return c.accepte_le if c else None

    @property
    def reglement_version_acceptee(self):
        c = self.dernier_reglement()
        return c.version if c else ""

    def accepter_reglement(self, version):
        """Enregistre l'acceptation de cette version du règlement (historique conservé)."""
        from accounts.visibilite import enregistrer_consentement
        return enregistrer_consentement(self.user, "REGLEMENT_ROSTER", version)

    @classmethod
    def visibles(cls):
        """Profils du roster visibles des pourvoyeurs et du réseau : publiés et non passés en profil privé."""
        return cls.publies().exclude(user__profil_prive=True)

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
            # Décision enregistrée au nom du Conseil par l'utilisateur connecté : date du jour et auteur
            # par défaut (l'utilisateur), conservés pour l'audit. Seul un refus exige un motif (vérifié plus haut).
            date_decision = date_decision or timezone.localdate()
            if date_decision > timezone.localdate():
                raise ValidationError("La date de décision du Conseil ne peut pas être future.")
            if not (auteur_decision or "").strip():
                auteur_decision = f"Enregistré pour le Conseil par {par.get_full_name() or par.email}"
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

    @property
    def a_change_depuis_validation(self):
        return bool(
            self.statut in {"VALIDE", "SOUMIS"}
            and self.profil_modifie_le and self.date_validation
            and self.profil_modifie_le > self.date_validation
        )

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

    @property
    def secteurs_pour_pourvoyeurs(self):
        declarations = list(self.secteurs_structures.exclude(statut_declaration="RETIRE"))
        selectionnes = [
                declaration.secteur.libelle
                for declaration in declarations
                if declaration.partage_pourvoyeur
            ]
        libres = _lignes_libres(self.secteurs_autres)
        if not declarations and not libres and self.secteurs_experience.strip():
            libres.extend(_lignes_libres(self.secteurs_experience))
        return list(dict.fromkeys(selectionnes + libres))

    @property
    def zones_pour_pourvoyeurs(self):
        declarations = list(self.zones_structurees.exclude(statut_declaration="RETIRE"))
        selectionnes = [
                declaration.zone.libelle
                for declaration in declarations
                if declaration.partage_pourvoyeur
            ]
        libres = _lignes_libres(self.zones_autres)
        if not declarations and not libres and self.experience_geographique.strip():
            libres.extend(_lignes_libres(self.experience_geographique))
        return list(dict.fromkeys(selectionnes + libres))

    @property
    def certifications_pour_pourvoyeurs(self):
        return [
            ligne for ligne in self.certifications_structurees.filter(
                statut_declaration="ACTIF", partage_pourvoyeur=True
            ) if not ligne.est_expiree
        ]

    @property
    def experiences_pour_pourvoyeurs(self):
        return [
            ligne for ligne in self.experiences_structurees.filter(
                statut_declaration="ACTIF", partage_pourvoyeur=True
            )
        ]


class ConsultantExpertise(ConsultantDeclarationMixin):
    NIVEAU_CHOICES = (
        ("INITIATION", "Initiation — notions ou formation en cours"),
        ("PRATIQUE", "Pratique — expérience avec accompagnement"),
        ("AUTONOME", "Autonome — réalise les missions de façon indépendante"),
        ("REFERENT", "Référent — expertise approfondie et capacité à accompagner d’autres personnes"),
    )

    profil = models.ForeignKey(
        ConsultantProfile, on_delete=models.CASCADE, related_name="expertises_structurees"
    )
    expertise = models.ForeignKey(Expertise, on_delete=models.PROTECT, related_name="consultants")
    niveau_declare = models.CharField(max_length=12, choices=NIVEAU_CHOICES, blank=True)
    annees_experience = models.PositiveSmallIntegerField(null=True, blank=True)
    precision_libre = models.CharField(max_length=255, blank=True)
    partage_pourvoyeur = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("expertise__ordre", "expertise__libelle")
        constraints = [
            models.UniqueConstraint(fields=("profil", "expertise"), name="uniq_consultant_expertise"),
        ]


class ConsultantSecteur(ConsultantDeclarationMixin):
    profil = models.ForeignKey(
        ConsultantProfile, on_delete=models.CASCADE, related_name="secteurs_structures"
    )
    secteur = models.ForeignKey(SecteurActivite, on_delete=models.PROTECT, related_name="consultants")
    precision_libre = models.CharField(max_length=255, blank=True)
    partage_pourvoyeur = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("secteur__ordre", "secteur__libelle")
        constraints = [
            models.UniqueConstraint(fields=("profil", "secteur"), name="uniq_consultant_secteur"),
        ]


class ConsultantLangue(ConsultantDeclarationMixin):
    NIVEAU_CHOICES = (
        # Échelle simple proposée à la candidature
        ("DEBUTANT", "Débutant"),
        ("MOYEN", "Moyen"),
        ("COURANT", "Courant"),
        ("MAITRISE", "Maîtrise ou langue maternelle"),
        # Anciens niveaux (CECRL) conservés pour les profils déjà renseignés
        ("MATERNELLE", "Langue maternelle"),
        ("A1", "A1 — Débutant"),
        ("A2", "A2 — Élémentaire"),
        ("B1", "B1 — Intermédiaire"),
        ("B2", "B2 — Indépendant"),
        ("C1", "C1 — Autonome"),
        ("C2", "C2 — Maîtrise"),
    )

    profil = models.ForeignKey(
        ConsultantProfile, on_delete=models.CASCADE, related_name="langues_structurees"
    )
    langue = models.ForeignKey(Langue, on_delete=models.PROTECT, related_name="consultants")
    # Le niveau n'est plus demandé à la candidature (cahier des charges) ; les niveaux déjà déclarés sont conservés.
    niveau_declare = models.CharField(max_length=12, choices=NIVEAU_CHOICES, blank=True)
    partage_pourvoyeur = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("langue__ordre", "langue__libelle")
        constraints = [
            models.UniqueConstraint(fields=("profil", "langue"), name="uniq_consultant_langue"),
        ]


class ConsultantZoneGeographique(ConsultantDeclarationMixin):
    profil = models.ForeignKey(
        ConsultantProfile, on_delete=models.CASCADE, related_name="zones_structurees"
    )
    zone = models.ForeignKey(
        ZoneGeographique, on_delete=models.PROTECT, related_name="consultants"
    )
    precision_libre = models.CharField(max_length=255, blank=True)
    partage_pourvoyeur = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("zone__ordre", "zone__libelle")
        constraints = [
            models.UniqueConstraint(fields=("profil", "zone"), name="uniq_consultant_zone"),
        ]


class ConsultantCertification(ConsultantDeclarationMixin):
    profil = models.ForeignKey(
        ConsultantProfile, on_delete=models.CASCADE, related_name="certifications_structurees"
    )
    # Certification choisie dans la liste commune ; vide pour une saisie « Autre » (alors `intitule` porte le texte).
    certification = models.ForeignKey(
        "Certification", null=True, blank=True, on_delete=models.PROTECT, related_name="consultants"
    )
    intitule = models.CharField(max_length=180)
    organisme = models.CharField(max_length=180, blank=True)
    domaine = models.CharField(max_length=120, blank=True)
    date_obtention = models.DateField(null=True, blank=True)
    date_expiration = models.DateField(null=True, blank=True)
    reference_verification = models.URLField(max_length=500, blank=True)
    preuve = SecureFileField(
        profile="piece",
        private=True,
        upload_to="roster/certifications/",
        null=True,
        blank=True,
    )
    partage_pourvoyeur = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-date_obtention", "intitule", "pk")

    def clean(self):
        super().clean()
        if self.date_obtention and self.date_expiration and self.date_expiration < self.date_obtention:
            raise ValidationError({"date_expiration": "L’expiration ne peut pas précéder l’obtention."})

    @property
    def est_expiree(self):
        return bool(self.date_expiration and self.date_expiration < timezone.localdate())


class ConsultantExperience(ConsultantDeclarationMixin):
    profil = models.ForeignKey(
        ConsultantProfile, on_delete=models.CASCADE, related_name="experiences_structurees"
    )
    titre_role = models.CharField(max_length=180)
    resume_partageable = models.TextField(blank=True)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    employeur_client_prive = models.CharField(max_length=180, blank=True)
    secteurs = models.ManyToManyField(SecteurActivite, blank=True, related_name="experiences_consultants")
    expertises = models.ManyToManyField(Expertise, blank=True, related_name="experiences_consultants")
    zones = models.ManyToManyField(ZoneGeographique, blank=True, related_name="experiences_consultants")
    preuve = SecureFileField(
        profile="piece",
        private=True,
        upload_to="roster/experiences/",
        null=True,
        blank=True,
    )
    partage_pourvoyeur = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)
    mis_a_jour_le = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-date_debut", "titre_role", "pk")

    def clean(self):
        super().clean()
        if self.date_fin and self.date_fin < self.date_debut:
            raise ValidationError({"date_fin": "La date de fin ne peut pas précéder la date de début."})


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
