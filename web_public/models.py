from django.conf import settings
import secrets
from datetime import date

from django.core.validators import MinValueValidator
from django.db import models


class ParametresAssociation(models.Model):
    """Coordonnées et tarifs de l'association, modifiables depuis le backoffice.

    Une seule ligne (pk=1), créée à la demande avec les valeurs d'origine. Les tarifs
    affichés sur le site viennent d'ici; les montants réellement encaissés restent saisis
    par la trésorerie à chaque paiement.
    """

    # --- Coordonnées ---
    adresse = models.TextField(
        default="Hamdallaye ACI 2000, Bamako, Mali",
        help_text="Une ligne par ligne d'adresse.",
    )
    telephone = models.CharField(
        "Téléphone affiché", max_length=40, default="76 56 03 06",
        help_text="Tel qu'il s'écrit sur le site, avec des espaces (ex. 76 56 03 06).",
    )
    telephone_href = models.CharField(
        "Téléphone pour le lien d'appel", max_length=20, default="+22376560306",
        help_text="Le même numéro, sans espaces et avec l'indicatif du pays (+223…). Il sert seulement au lien « appeler » "
                  "quand on touche le numéro sur téléphone ; il n'est pas affiché.",
    )
    email = models.EmailField("Email de contact", default="contact@amee-ml.com")
    linkedin = models.URLField(
        default="https://www.linkedin.com/company/association-malienne-de-l-evaluation-environnementale/",
        blank=True,
    )
    facebook = models.URLField("Facebook", blank=True)
    youtube = models.URLField("YouTube", blank=True)
    instagram = models.URLField("Instagram", blank=True)
    x_twitter = models.URLField("X (Twitter)", blank=True)
    whatsapp = models.CharField(
        "Numéro WhatsApp", max_length=20, blank=True,
        help_text="Format international, chiffres seulement (ex. 22376560306). Vide = pas de bouton WhatsApp sur le site.",
    )
    recepisse = models.CharField("Récépissé", max_length=60, default="Récépissé N° 0134/G-DB", blank=True)
    date_creation = models.DateField("Date de création de l'association", default=date(2016, 10, 12))

    # --- Tarifs (FCFA) ---
    frais_adhesion = models.PositiveIntegerField("Frais d'adhésion (FCFA)", default=5000, validators=[MinValueValidator(0)])
    cotisation_annuelle = models.PositiveIntegerField("Cotisation annuelle (FCFA)", default=10000, validators=[MinValueValidator(0)])
    cotisation_bureau_etude = models.PositiveIntegerField(
        "Cotisation annuelle d'un bureau d'études (FCFA)", default=100000, validators=[MinValueValidator(0)])

    # --- Protection des données ---
    apdp_recepisse = models.CharField(
        "Référence du récépissé APDP", max_length=120, blank=True,
        help_text="À renseigner à réception, exactement comme sur le document. Tant que ce champ est vide, "
                  "les pages légales indiquent que la démarche est en cours.",
    )

    # --- Copie des messages du formulaire de contact ---
    contact_copie_active = models.BooleanField(
        "Envoyer une copie des messages de contact", default=True,
        help_text="Cochée : les adresses ci-dessous reçoivent chaque message. Décochez pour mettre les copies en pause sans effacer la liste.",
    )
    contact_copie_emails = models.TextField(
        "Adresses en copie", blank=True,
        help_text="Une adresse par ligne (ou séparées par des virgules). Ces personnes reçoivent chaque message "
                  "du formulaire de contact en copie cachée : le visiteur et les autres destinataires ne les voient pas.",
    )

    # --- Durées de conservation (mois) ---
    conservation_messages_mois = models.PositiveIntegerField(
        "Messages et pièces jointes (mois après le dernier message)", default=24, validators=[MinValueValidator(1)],
        help_text="Une conversation dont la relation n'est plus active est supprimée après cette durée.")
    conservation_tickets_mois = models.PositiveIntegerField(
        "Tickets d'assistance résolus (mois après la résolution)", default=24, validators=[MinValueValidator(1)])
    conservation_incidents_sans_suite_mois = models.PositiveIntegerField(
        "Signalements classés sans suite (mois après la clôture)", default=12, validators=[MinValueValidator(1)])
    conservation_incidents_sanction_mois = models.PositiveIntegerField(
        "Signalements avec sanction (mois après la fin des effets)", default=36, validators=[MinValueValidator(1)],
        help_text="Un bannissement n'est jamais supprimé automatiquement.")
    conservation_notifications_mois = models.PositiveIntegerField(
        "Notifications lues (mois)", default=12, validators=[MinValueValidator(1)])

    conservation_contacts_mois = models.PositiveIntegerField(
        "Messages du formulaire de contact (mois)", default=24, validators=[MinValueValidator(1)],
        help_text="Un message reçu est supprimé de la liste après cette durée (un message encore « Nouveau » n'est jamais supprimé).")

    conservation_courrier_jours = models.PositiveIntegerField(
        "Journal des e-mails envoyés (jours)", default=30, validators=[MinValueValidator(1)],
        help_text="Destinataire, objet et date; le contenu est supprimé dès l'envoi.")
    conservation_courrier_echec_jours = models.PositiveIntegerField(
        "Journal des e-mails en échec (jours)", default=90, validators=[MinValueValidator(1)])

    # --- Envoi des e-mails (file d'attente) ---
    courrier_taille_lot = models.PositiveIntegerField(
        "E-mails envoyés à chaque vague", default=50, validators=[MinValueValidator(1)],
        help_text="Nombre maximal d'e-mails qui partent à chaque minute.")
    courrier_plafond_heure = models.PositiveIntegerField(
        "Plafond d'e-mails par heure", default=150, validators=[MinValueValidator(1)],
        help_text="Limite de l'hébergeur pour la file d'attente. Gardez une marge : la lettre d'information "
                  "et les e-mails immédiats (inscription, mot de passe) ne passent pas par la file.")

    # --- Réseau de contacts ---
    max_demandes_contact_en_attente = models.PositiveIntegerField(
        "Plafond de demandes de mise en relation en attente", default=20, validators=[MinValueValidator(1)],
        help_text="Nombre maximal de demandes en attente de réponse qu'un pourvoyeur ou un consultant peut avoir en même temps.",
    )

    delai_nouvelle_demande_jours = models.PositiveIntegerField(
        "Délai avant de redemander une mise en relation (jours)", default=30, validators=[MinValueValidator(1)],
        help_text="Après un refus, ou un accès retiré par le consultant, le demandeur doit attendre ce nombre de jours "
                  "avant de lui faire une nouvelle demande.",
    )

    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Paramètres de l'association"
        verbose_name_plural = "Paramètres de l'association"

    def __str__(self):
        return "Paramètres de l'association"

    def save(self, *args, **kwargs):
        self.pk = 1  # singleton
        super().save(*args, **kwargs)

    @classmethod
    def charger(cls):
        return cls.objects.get_or_create(pk=1)[0]

    @property
    def contact_copies(self):
        """Adresses à mettre en copie cachée des messages de contact (vide si les copies sont désactivées)."""
        if not self.contact_copie_active:
            return []
        brut = (self.contact_copie_emails or "").replace(";", ",").replace("\n", ",")
        vues, adresses = set(), []
        for morceau in brut.split(","):
            adresse = morceau.strip()
            if adresse and adresse.lower() not in vues:
                vues.add(adresse.lower())
                adresses.append(adresse)
        return adresses

    @property
    def whatsapp_chiffres(self):
        return "".join(c for c in (self.whatsapp or "") if c.isdigit())

    @property
    def reseaux(self):
        """Réseaux sociaux renseignés, dans l'ordre d'affichage : [(clé, libellé, adresse)]. Un champ vide n'apparaît pas."""
        liste = (
            ("linkedin", "LinkedIn", self.linkedin), ("facebook", "Facebook", self.facebook),
            ("youtube", "YouTube", self.youtube), ("instagram", "Instagram", self.instagram),
            ("x", "X", self.x_twitter),
        )
        return [(cle, libelle, url) for cle, libelle, url in liste if url]

    @property
    def lignes_adresse(self):
        return [ligne.strip() for ligne in self.adresse.splitlines() if ligne.strip()]

    @property
    def total_a_regler(self):
        return self.frais_adhesion + self.cotisation_annuelle


class AbonneNewsletter(models.Model):
    """Abonné à la lettre d'information. L'inscription est immédiate ; « en attente » ne concerne que d'anciennes demandes jamais confirmées."""

    STATUT_CHOICES = (
        ("EN_ATTENTE", "Ancienne demande non confirmée"),
        ("CONFIRME", "Abonné"),
        ("DESABONNE", "Désabonné"),
    )

    email = models.EmailField(unique=True)
    langue = models.CharField(max_length=5, default="fr")
    statut = models.CharField(max_length=12, choices=STATUT_CHOICES, default="EN_ATTENTE")
    # Jeton secret: sert au lien de confirmation et au lien de désabonnement.
    jeton = models.CharField(max_length=64, unique=True, editable=False)
    consentement_le = models.DateTimeField(null=True, blank=True)
    cree_le = models.DateTimeField(auto_now_add=True)
    confirme_le = models.DateTimeField(null=True, blank=True)
    desabonne_le = models.DateTimeField(null=True, blank=True)
    confirmation_envoyee_le = models.DateTimeField(null=True, blank=True)
    desabonne_par = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+",
        help_text="Renseigné quand c'est le Bureau qui a désabonné l'adresse (annulable) ; vide si la personne s'est désabonnée elle-même.",
    )

    class Meta:
        verbose_name = "Abonné à la newsletter"
        verbose_name_plural = "Abonnés à la newsletter"
        ordering = ["-cree_le"]

    def __str__(self):
        return f"{self.email} ({self.get_statut_display()})"

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        if not self.jeton:
            self.jeton = secrets.token_urlsafe(32)
        super().save(*args, **kwargs)


class EditionNewsletter(models.Model):
    """Un envoi à tous les abonnés : « Nouveautés » (composé tout seul quand de nouvelles publications paraissent)
    ou « Mise en avant » (un ou plusieurs contenus choisis par le Bureau, même anciens).

    Une mise en avant reste en brouillon tant que le Bureau n'a pas demandé l'envoi. Ensuite, comme pour les
    nouveautés, la commande `envoyer_newsletter` (cron) envoie l'édition par lots, sans doubler personne.
    """

    AUTO, MANUELLE = "AUTO", "MANUELLE"
    ORIGINE_CHOICES = ((AUTO, "Nouveautés"), (MANUELLE, "Mise en avant"))
    BROUILLON, EN_COURS, TERMINEE = "BROUILLON", "EN_COURS", "TERMINEE"

    sujet = models.CharField(max_length=200)
    corps = models.TextField()
    periode_debut = models.DateTimeField()
    cree_le = models.DateTimeField(auto_now_add=True)
    terminee_le = models.DateTimeField(null=True, blank=True)
    origine = models.CharField(max_length=10, choices=ORIGINE_CHOICES, default=AUTO)
    introduction = models.TextField("Message", blank=True)
    elements = models.JSONField(default=list, blank=True)   # publications de l'envoi : titre, lien, résumé
    contenus_choisis = models.JSONField(default=list, blank=True)   # ["article:12", "galerie:3", ...] pour une mise en avant
    envoi_demande_le = models.DateTimeField(null=True, blank=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-cree_le"]

    def __str__(self):
        return f"{self.sujet} ({self.cree_le:%d/%m/%Y})"

    @property
    def etat(self):
        if self.terminee_le:
            return self.TERMINEE
        if self.origine == self.MANUELLE and not self.envoi_demande_le:
            return self.BROUILLON
        return self.EN_COURS

    @property
    def etat_libelle(self):
        return {"BROUILLON": "Brouillon", "EN_COURS": "En cours d'envoi", "TERMINEE": "Envoyée"}[self.etat]


class EnvoiNewsletter(models.Model):
    """Trace de l'envoi d'une édition à un abonné (permet de reprendre un envoi interrompu)."""

    edition = models.ForeignKey(EditionNewsletter, on_delete=models.CASCADE, related_name="envois")
    abonne = models.ForeignKey(AbonneNewsletter, on_delete=models.CASCADE, related_name="envois")
    envoye_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["edition", "abonne"], name="un_envoi_par_abonne_et_edition")]


class QuestionFrequente(models.Model):
    """Une question de la FAQ (aide rapide du site). Gérée dans le backoffice.

    La réponse peut contenir {frais_adhesion}, {cotisation_annuelle} et {cotisation_bureau_etude} :
    les montants des paramètres de l'association y sont insérés, pour qu'ils ne soient jamais périmés.
    """

    question = models.CharField("Question", max_length=250)
    reponse = models.TextField("Réponse")
    ordre = models.PositiveSmallIntegerField("Ordre", default=100, help_text="Les plus petits d'abord.")
    actif = models.BooleanField("Affichée", default=True)

    class Meta:
        ordering = ["ordre", "pk"]
        verbose_name = "Question fréquente"
        verbose_name_plural = "Questions fréquentes"

    def __str__(self):
        return self.question

    def reponse_affichee(self, params):
        """Réponse avec les montants à jour (une accolade inconnue reste telle quelle, jamais d'erreur)."""
        from collections import defaultdict

        class Reste(defaultdict):
            def __missing__(self, cle):
                return "{" + cle + "}"

        def fcfa(montant):
            return f"{montant:,}".replace(",", "\u202f") + " FCFA"

        valeurs = Reste(str, frais_adhesion=fcfa(params.frais_adhesion), cotisation_annuelle=fcfa(params.cotisation_annuelle),
                        cotisation_bureau_etude=fcfa(params.cotisation_bureau_etude))
        try:
            return self.reponse.format_map(valeurs)
        except (ValueError, IndexError):
            return self.reponse


class MessageContact(models.Model):
    """Message écrit depuis le formulaire de contact du site. Le Bureau le consulte et suit son traitement ;
    l'application n'envoie aucune réponse (on répond par e-mail, depuis la boîte habituelle)."""

    NOUVEAU, LU, REPONDU, SPAM = "NOUVEAU", "LU", "REPONDU", "SPAM"
    STATUT_CHOICES = ((NOUVEAU, "Nouveau"), (LU, "Lu"), (REPONDU, "Répondu"), (SPAM, "Spam"))

    prenom = models.CharField("Prénom", max_length=80)
    nom = models.CharField("Nom", max_length=80)
    email = models.EmailField("Adresse e-mail")
    telephone = models.CharField("Téléphone", max_length=25, blank=True)
    objet = models.CharField("Objet", max_length=150)
    message = models.TextField("Message")
    cree_le = models.DateTimeField("Reçu le", auto_now_add=True)
    statut = models.CharField(max_length=10, choices=STATUT_CHOICES, default=NOUVEAU, db_index=True)
    lu_le = models.DateTimeField(null=True, blank=True)
    repondu_le = models.DateTimeField(null=True, blank=True)
    repondu_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-cree_le", "-pk"]
        verbose_name = "Message reçu"
        verbose_name_plural = "Messages reçus"

    def __str__(self):
        return f"{self.nom_complet} — {self.objet}"

    @property
    def nom_complet(self):
        return f"{self.prenom} {self.nom}".strip()


class ExpediteurBloque(models.Model):
    """Adresse dont les messages sont ignorés par le formulaire de contact (spam signalé par le Bureau).

    Le visiteur ne voit aucune différence (même réponse qu'un envoi normal), rien n'est enregistré ni envoyé.
    Le Bureau peut lever le blocage à tout moment depuis l'onglet « Spams » des messages reçus.
    """

    email = models.EmailField(unique=True)
    bloque_le = models.DateTimeField(auto_now_add=True)
    bloque_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-bloque_le"]
        verbose_name = "Expéditeur bloqué"
        verbose_name_plural = "Expéditeurs bloqués"

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.email = self.email.strip().lower()
        super().save(*args, **kwargs)

    @classmethod
    def est_bloque(cls, email):
        return cls.objects.filter(email=(email or "").strip().lower()).exists()
