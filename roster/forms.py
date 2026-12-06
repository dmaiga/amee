from django import forms
from django.db import transaction
from django.db.models import Q
from django.forms import ModelForm
from roster import referentiel
from roster import reglement
from roster.models import (
    CatalogProposal,
    ConsultantExpertise,
    ConsultantProfile,
    ConsultantCertification,
    ConsultantExperience,
    Expertise,
    Langue,
    SecteurActivite,
    ZoneGeographique,
    SecteurActivite,
    ZoneGeographique,
)
from roster.services.profil import synchroniser_declarations_consultant
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone


class CatalogProposalForm(forms.ModelForm):
    class Meta:
        model = CatalogProposal
        fields = ("type_terme", "libelle_propose", "definition_proposee", "justification")
        labels = {
            "type_terme": "Type de terme manquant",
            "libelle_propose": "Nom proposé",
            "definition_proposee": "Définition ou précision (facultatif)",
            "justification": "Pourquoi ce terme est-il utile ?",
        }
        widgets = {
            "definition_proposee": forms.Textarea(attrs={"rows": 3}),
            "justification": forms.Textarea(attrs={"rows": 3}),
        }

    CATALOGUES = {
        "EXPERTISE": Expertise,
        "SECTEUR": SecteurActivite,
        "LANGUE": Langue,
        "GEOGRAPHIE": ZoneGeographique,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs["class"] = (
                "select select-bordered w-full" if isinstance(champ.widget, forms.Select)
                else "textarea textarea-bordered w-full" if isinstance(champ.widget, forms.Textarea)
                else "input input-bordered w-full"
            )

    def clean_libelle_propose(self):
        libelle = " ".join(self.cleaned_data["libelle_propose"].split())
        type_terme = self.data.get("type_terme")
        modele = self.CATALOGUES.get(type_terme)
        if not modele:
            return libelle
        if modele.objects.filter(est_actif=True, libelle__iexact=libelle).exists():
            raise ValidationError("Ce terme existe déjà dans le référentiel. Choisissez-le dans la liste du profil.")
        return libelle

    def clean(self):
        cleaned = super().clean()
        type_terme = cleaned.get("type_terme")
        libelle = cleaned.get("libelle_propose")
        if type_terme and libelle and CatalogProposal.objects.filter(
            type_terme=type_terme,
            libelle_propose__iexact=libelle,
            statut="A_EXAMINER",
        ).exists():
            self.add_error("libelle_propose", "Une proposition identique attend déjà son examen.")
        return cleaned


class ConsultantCertificationForm(forms.ModelForm):
    class Meta:
        model = ConsultantCertification
        fields = (
            "intitule", "organisme", "domaine", "date_obtention", "date_expiration",
            "reference_verification", "preuve", "partage_client",
        )
        widgets = {
            "date_obtention": forms.DateInput(attrs={"type": "date"}),
            "date_expiration": forms.DateInput(attrs={"type": "date"}),
            "preuve": forms.ClearableFileInput(),
            "partage_client": forms.CheckboxInput(),
        }
        labels = {
            "intitule": "Certification ou qualification",
            "organisme": "Organisme émetteur",
            "domaine": "Domaine",
            "date_obtention": "Date d’obtention",
            "date_expiration": "Date d’expiration (facultatif)",
            "reference_verification": "Lien de vérification (facultatif)",
            "preuve": "Justificatif privé",
            "partage_client": "Autoriser l’affichage de ce titre aux pourvoyeurs après vérification",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["partage_client"].initial = self.instance.partage_client
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "checkbox checkbox-sm"
            elif isinstance(field.widget, forms.ClearableFileInput):
                field.widget.attrs["class"] = "file-input file-input-bordered w-full"
            elif isinstance(field.widget, forms.DateInput):
                field.widget.attrs["class"] = "input input-bordered w-full"
            else:
                field.widget.attrs["class"] = "input input-bordered w-full"


class ConsultantExperienceForm(forms.ModelForm):
    class Meta:
        model = ConsultantExperience
        fields = (
            "titre_role", "resume_partageable", "date_debut", "date_fin",
            "secteurs", "expertises", "zones", "employeur_client_prive", "preuve", "partage_client",
        )
        widgets = {
            "resume_partageable": forms.Textarea(attrs={"rows": 3}),
            "date_debut": forms.DateInput(attrs={"type": "date"}),
            "date_fin": forms.DateInput(attrs={"type": "date"}),
            "secteurs": forms.CheckboxSelectMultiple(),
            "expertises": forms.CheckboxSelectMultiple(),
            "zones": forms.CheckboxSelectMultiple(),
            "preuve": forms.ClearableFileInput(),
            "partage_client": forms.CheckboxInput(),
        }
        labels = {
            "titre_role": "Rôle ou intitulé de mission",
            "resume_partageable": "Résumé expurgé partageable",
            "date_debut": "Début",
            "date_fin": "Fin (laisser vide si en cours)",
            "secteurs": "Secteurs concernés",
            "expertises": "Expertises mobilisées",
            "zones": "Zones concernées",
            "employeur_client_prive": "Employeur ou client (privé)",
            "preuve": "Pièce justificative privée (facultatif)",
            "partage_client": "Autoriser le partage du résumé avec les pourvoyeurs après vérification",
        }
        help_texts = {
            "employeur_client_prive": "Cette information n’est jamais affichée aux pourvoyeurs.",
            "resume_partageable": "N’indiquez pas de nom de client ni d’information confidentielle ici.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("secteurs", "expertises", "zones"):
            field = self.fields[name]
            relation = getattr(self.instance, name)
            ids_existants = relation.values_list("pk", flat=True) if self.instance.pk else []
            modele = field.queryset.model
            field.queryset = modele.objects.filter(Q(est_actif=True) | Q(pk__in=ids_existants)).order_by("ordre", "libelle")
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxSelectMultiple):
                field.widget.attrs["class"] = "checkbox checkbox-sm"
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "checkbox checkbox-sm"
            elif isinstance(field.widget, forms.ClearableFileInput):
                field.widget.attrs["class"] = "file-input file-input-bordered w-full"
            elif isinstance(field.widget, forms.Textarea):
                field.widget.attrs["class"] = "textarea textarea-bordered w-full"
            elif isinstance(field.widget, forms.DateInput):
                field.widget.attrs["class"] = "input input-bordered w-full"
            else:
                field.widget.attrs["class"] = "input input-bordered w-full"


ConsultantCertificationFormSet = forms.modelformset_factory(
    ConsultantCertification,
    form=ConsultantCertificationForm,
    extra=1,
    can_delete=True,
    max_num=20,
    absolute_max=40,
)
ConsultantExperienceFormSet = forms.modelformset_factory(
    ConsultantExperience,
    form=ConsultantExperienceForm,
    extra=1,
    can_delete=True,
    max_num=30,
    absolute_max=60,
)


class ConsultantApplicationForm(ModelForm):
    """Formulaire d'intégration au roster.

    Tous ses champs relèvent du profil roster: les modifier remet un profil validé en
    validation. La disponibilité se change à part (`ConsultantDisponibiliteForm`).
    """

    mots_cles = forms.MultipleChoiceField(
        label="Domaines d'expertise principaux",
        choices=(),
        widget=forms.CheckboxSelectMultiple,
        help_text=f"Choisissez jusqu'à {referentiel.MAX_MOTS_CLES} domaines dans la liste.",
        error_messages={"required": "Choisissez au moins un domaine d'expertise."},
    )

    publier_profil = forms.BooleanField(
        required=False,
        label="Montrer mon nom, mon prénom et ma photo aux pourvoyeurs d'emploi connectés",
    )

    accepte_reglement = forms.BooleanField(
        required=True,
        label="J'ai lu et j'accepte le règlement du roster AMEE.",
        error_messages={"required": "Vous devez accepter le règlement du roster pour continuer."},
    )

    def clean_accepte_reglement(self):
        if not settings.DEBUG and not settings.ROSTER_REGLEMENT_APPROUVE:
            raise forms.ValidationError("Le règlement du roster est en cours de validation.")
        return True

    class Meta:
        model = ConsultantProfile

        fields = [
            # ===== ELIGIBILITE =====
            "cv_document",

            # ===== FORMATION ET ELIGIBILITE =====
            "diplome_principal_niveau",
            "diplome_principal_intitule",
            "diplome_principal_environnement",
            "annee_diplome_principal",
            "autre_diplome_pertinent",
            "annee_autre_diplome",

            # ===== PROFIL CONSULTANT =====
            "titre_professionnel",
            "resume_public",
            "annees_experience_ees",
            "niveau_seniorite",
            "statut_professionnel",
            "domaines_autres",
            "langue_autre_nom",

            "cv_public",
             
            "lien_linkedin",
            "email_professionnel",
            "telephone_professionnel",
        ]

        widgets = {
            "cv_document": forms.FileInput(), 
            "cv_public": forms.FileInput(),
            "resume_public": forms.Textarea(attrs={"rows": 4}),
        }

    # ==================================================
    # DAISYUI AUTO STYLING
    # ==================================================
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cv_document"].required = True
        for nom in ("annees_experience_ees", "diplome_principal_niveau", "diplome_principal_intitule", "annee_diplome_principal"):
            self.fields[nom].required = True
        self._preparer_expertises()
        self._preparer_langues()
        self._preparer_secteurs_zones()
        self._preremplir_depuis_l_adhesion()
        # Une nouvelle soumission exige un choix explicite ; aucune case précochée.
        self.fields["accepte_reglement"].initial = False
        if self.instance.pk:
            self.fields["publier_profil"].initial = self.instance.publication_publique
        
        self.fields["resume_public"].widget.attrs["placeholder"] = \
                    "Décrivez brièvement votre parcours et vos points forts en quelques lignes..."
        
        for name, field in self.fields.items():
            widget = field.widget

            if isinstance(widget, forms.CheckboxSelectMultiple):
                widget.attrs["class"] = "checkbox checkbox-sm"
                continue

            if isinstance(widget, forms.CheckboxInput):
                widget.attrs["class"] = "toggle toggle-success"
                continue

            if isinstance(widget, forms.Select):
                widget.attrs["class"] = "select select-bordered w-full"
                continue

            if isinstance(widget, forms.FileInput):
                widget.attrs["class"] = "file-input file-input-bordered w-full"
                continue

            if isinstance(widget, forms.Textarea):
                widget.attrs["class"] = "textarea textarea-bordered w-full"
                continue

            widget.attrs["class"] = "input input-bordered w-full"

    # ==================================================
    # VALIDATION METIER
    # ==================================================
 
    # ==================================================
    # ELIGIBILITE
    # ==================================================
    # Les contacts professionnels ne sont pas évalués par le Bureau: les changer ne remet pas en validation.
    SANS_REVALIDATION = {"email_professionnel", "telephone_professionnel"}

    CHAMPS_ELIGIBILITE = (
        "diplome_principal_niveau", "diplome_principal_intitule", "diplome_principal_environnement",
        "annee_diplome_principal", "autre_diplome_pertinent", "annee_autre_diplome", "annees_experience_ees",
    )

    def _preremplir_depuis_l_adhesion(self):
        """Évite de redemander ce que le candidat a déjà déclaré à l'adhésion."""
        if self.instance.diplome_principal_niveau:
            return
        adhesion = getattr(self.instance.user, "membership", None) if self.instance.user_id else None
        if adhesion is None:
            return
        # `initial` contient déjà les champs vides du profil: on les remplace explicitement.
        self.initial["diplome_principal_niveau"] = adhesion.diplome_niveau
        self.initial["diplome_principal_intitule"] = adhesion.diplome_intitule
        self.initial["diplome_principal_environnement"] = adhesion.eligibilite_option == "OPTION1"
        if str(adhesion.annee_diplome or "").isdigit():
            self.initial["annee_diplome_principal"] = int(adhesion.annee_diplome)

    # --- Langues avec niveau CECRL ---
    def _preparer_expertises(self):
        relations = list(self.instance.expertises_structurees.select_related("expertise")) if self.instance.pk else []
        relation_par_code = {relation.expertise.code: relation for relation in relations}
        codes_legacy = list(dict.fromkeys(self.instance.mots_cles or []))
        relation_ids = [relation.expertise_id for relation in relations]
        self.expertise_terms = list(
            Expertise.objects.filter(Q(est_actif=True) | Q(pk__in=relation_ids)).order_by("ordre", "libelle")
        )
        codes_connus = {term.code for term in self.expertise_terms}
        self.codes_expertises_legacy_inconnus = [code for code in codes_legacy if code not in codes_connus]
        choices = [(term.code, term.libelle) for term in self.expertise_terms]
        choices.extend((code, f"Code historique à rapprocher : {code}") for code in self.codes_expertises_legacy_inconnus)
        self.fields["mots_cles"].choices = choices

        initial_codes = []
        for term in self.expertise_terms:
            relation = relation_par_code.get(term.code)
            if relation:
                if relation.etat_revue != "RETIRE":
                    initial_codes.append(term.code)
            elif term.code in codes_legacy:
                initial_codes.append(term.code)
        initial_codes.extend(self.codes_expertises_legacy_inconnus)
        self.fields["mots_cles"].initial = initial_codes
        self.current_expertise_codes = set(relation_par_code)

        self.expertise_rows = []
        for term in self.expertise_terms:
            relation = relation_par_code.get(term.code)
            niveau_name = f"niveau_expertise_{term.pk}"
            annees_name = f"annees_expertise_{term.pk}"
            niveau = forms.ChoiceField(
                choices=[("", "Choisir un niveau")] + list(ConsultantExpertise.NIVEAU_CHOICES),
                required=False,
                label="Niveau déclaré",
                initial=relation.niveau_declare if relation else "",
            )
            annees = forms.IntegerField(
                required=False,
                min_value=0,
                max_value=60,
                label="Années dans ce domaine",
                initial=relation.annees_experience if relation else None,
            )
            self.fields[niveau_name] = niveau
            self.fields[annees_name] = annees
            self.expertise_rows.append({
                "code": term.code,
                "checkbox": term.code,
                "niveau": self[niveau_name],
                "annees": self[annees_name],
            })

        for code in self.codes_expertises_legacy_inconnus:
            self.expertise_rows.append({"code": code, "checkbox": code, "niveau": None, "annees": None})

    @property
    def champs_expertises(self):
        choix = list(self["mots_cles"])
        return [dict(row, champ=choix[index]) for index, row in enumerate(self.expertise_rows)]

    def _preparer_langues(self):
        niveaux = self.instance.langues_niveaux or {}
        choix = [("", "Je ne parle pas cette langue")] + referentiel.NIVEAUX_CECRL
        relations = list(self.instance.langues_structurees.select_related("langue")) if self.instance.pk else []
        relation_par_code = {relation.langue.code: relation for relation in relations}
        relation_ids = [relation.langue_id for relation in relations]
        self.langue_terms = list(
            Langue.objects.filter(Q(est_actif=True) | Q(pk__in=relation_ids)).order_by("ordre", "libelle")
        )
        codes_references = {term.code for term in self.langue_terms}
        self.niveaux_langues_non_references = {
            code: niveau for code, niveau in niveaux.items()
            if code != "autre" and code not in codes_references
        }
        for term in self.langue_terms:
            relation = relation_par_code.get(term.code)
            champ = forms.ChoiceField(choices=choix, required=False, label=term.libelle)
            champ.widget.attrs["class"] = "select select-bordered w-full"
            if relation:
                champ.initial = relation.niveau_declare if relation.etat_revue != "RETIRE" else ""
            else:
                champ.initial = niveaux.get(term.code, "")
            self.fields[f"langue_{term.code}"] = champ

        for code, libelle in [("autre", "Autre langue")]:
            champ = forms.ChoiceField(choices=choix, required=False, label=libelle)
            champ.widget.attrs["class"] = "select select-bordered w-full"
            champ.initial = niveaux.get(code, "")
            self.fields[f"langue_{code}"] = champ

    def _preparer_secteurs_zones(self):
        relations_secteurs = list(self.instance.secteurs_structures.select_related("secteur")) if self.instance.pk else []
        ids_secteurs = [relation.secteur_id for relation in relations_secteurs]
        self.secteur_terms = list(
            SecteurActivite.objects.filter(Q(est_actif=True) | Q(pk__in=ids_secteurs)).order_by("ordre", "libelle")
        )
        secteur_ids_selectionnes = [
            relation.secteur_id for relation in relations_secteurs if relation.etat_revue != "RETIRE"
        ]
        self.fields["secteurs_structures"] = forms.ModelMultipleChoiceField(
            label="Secteurs d’expérience",
            queryset=SecteurActivite.objects.filter(pk__in=[term.pk for term in self.secteur_terms]),
            required=False,
            initial=secteur_ids_selectionnes,
            widget=forms.CheckboxSelectMultiple,
            help_text="Sélectionnez les secteurs du catalogue. Ils pourront être filtrés par les pourvoyeurs après revue.",
        )

        relations_zones = list(self.instance.zones_structurees.select_related("zone")) if self.instance.pk else []
        ids_zones = [relation.zone_id for relation in relations_zones]
        self.zone_terms = list(
            ZoneGeographique.objects.filter(Q(est_actif=True) | Q(pk__in=ids_zones)).order_by("ordre", "libelle")
        )
        zones_ids_selectionnees = [
            relation.zone_id for relation in relations_zones if relation.etat_revue != "RETIRE"
        ]
        self.fields["zones_structurees"] = forms.ModelMultipleChoiceField(
            label="Zones géographiques d’expérience",
            queryset=ZoneGeographique.objects.filter(pk__in=[term.pk for term in self.zone_terms]),
            required=False,
            initial=zones_ids_selectionnees,
            widget=forms.CheckboxSelectMultiple,
            help_text="Sélectionnez les pays, régions ou zones du catalogue; les zones inconnues peuvent être proposées.",
        )

    @property
    def champs_langues(self):
        return [self[f"langue_{term.code}"] for term in self.langue_terms] + [self["langue_autre"]]

    def clean_mots_cles(self):
        codes = self.cleaned_data["mots_cles"]
        if len(codes) > referentiel.MAX_MOTS_CLES:
            raise ValidationError(f"Choisissez {referentiel.MAX_MOTS_CLES} domaines au maximum.")
        codes_actifs = {term.code for term in self.expertise_terms if term.est_actif}
        codes_existants = {term.code for term in self.expertise_terms}
        codes_inconnus_autorises = set(self.codes_expertises_legacy_inconnus)
        if any(code not in codes_actifs and code not in codes_existants and code not in codes_inconnus_autorises for code in codes):
            raise ValidationError("Un domaine sélectionné ne figure plus dans le catalogue actif.")
        for term in self.expertise_terms:
            if term.code in codes and not term.est_actif and term.code not in self.current_expertise_codes:
                raise ValidationError("Un domaine retiré ne peut pas être ajouté au profil.")
        return codes

    def clean_telephone_professionnel(self):
        return referentiel.normaliser_telephone(self.cleaned_data.get("telephone_professionnel", ""))

    def clean(self):
        cleaned = super().clean()
        niveaux = {}
        for term in self.langue_terms:
            niveau = cleaned.get(f"langue_{term.code}")
            if niveau:
                niveaux[term.code] = niveau
        niveau_autre = cleaned.get("langue_autre")
        if niveau_autre:
            niveaux["autre"] = niveau_autre
        if not niveaux:
            champ_erreur = f"langue_{self.langue_terms[0].code}" if self.langue_terms else "langue_autre"
            self.add_error(champ_erreur, "Indiquez au moins une langue de travail avec votre niveau.")
        if niveaux.get("autre") and not cleaned.get("langue_autre_nom"):
            self.add_error("langue_autre_nom", "Indiquez le nom de cette autre langue.")
        self._niveaux_langues = niveaux

        for term in self.expertise_terms:
            niveau = cleaned.get(f"niveau_expertise_{term.pk}")
            if term.code in (cleaned.get("mots_cles") or []):
                if not niveau:
                    self.add_error(f"niveau_expertise_{term.pk}", "Indiquez votre niveau pour ce domaine.")
        for nom, terms in (("secteurs_structures", self.secteur_terms), ("zones_structurees", self.zone_terms)):
            selection = cleaned.get(nom) or []
            ids_actifs_ou_existants = {term.pk for term in terms}
            if any(terme.pk not in ids_actifs_ou_existants for terme in selection):
                self.add_error(nom, "La sélection contient une entrée qui n’est plus disponible.")
        if cleaned.get("autre_diplome_pertinent") and not cleaned.get("annee_autre_diplome"):
            self.add_error("annee_autre_diplome", "Indiquez l'année d'obtention de cet autre diplôme.")
        return cleaned

    def _clean_annee(self, nom):
        annee = self.cleaned_data.get(nom)
        if annee is not None and not 1950 <= annee <= timezone.now().year:
            raise ValidationError(f"Indiquez une année entre 1950 et {timezone.now().year}.")
        return annee

    def clean_annee_diplome_principal(self):
        return self._clean_annee("annee_diplome_principal")

    def clean_annee_autre_diplome(self):
        return self._clean_annee("annee_autre_diplome")

    def clean_annees_experience_ees(self):
        annees = self.cleaned_data.get("annees_experience_ees")
        if annees is not None and annees > 60:
            raise ValidationError("Indiquez un nombre d'années plausible.")
        return annees

    # ==================================================
    # REVALIDATION
    # ==================================================
    @property
    def modifie_le_profil_valide(self):
        """Vrai si le profil est validé et que la soumission change au moins un champ roster."""
        champs = set(self._meta.fields) | {"mots_cles"} | {
            n for n in self.fields
            if n.startswith(("langue_", "niveau_expertise_", "annees_expertise_"))
        } | {"secteurs_structures", "zones_structurees"}
        champs -= self.SANS_REVALIDATION
        return self.instance.statut == "VALIDE" and bool(set(self.changed_data) & champs)

    # ==================================================
    # SAVE
    # ==================================================
    @transaction.atomic
    def save(self, user, commit=True):
        profil = self.instance
        etait_valide = profil.statut == "VALIDE"
        revalidation = self.modifie_le_profil_valide

        profil = super().save(commit=False)
        profil.user = user

        # Les relations sont la source; les champs JSON/texte sont des projections de compatibilité.
        termes_expertise = {term.code: term for term in self.expertise_terms}
        codes_selectionnes = self.cleaned_data["mots_cles"]
        codes_tries = [code for code in codes_selectionnes if code in termes_expertise]
        codes_inconnus = [code for code in codes_selectionnes if code not in termes_expertise]
        profil.mots_cles = codes_tries + codes_inconnus
        profil.langues_niveaux = {
            **self.niveaux_langues_non_references,
            **self._niveaux_langues,
        }
        libelles_niveaux = dict(referentiel.NIVEAUX_CECRL)
        if not self.niveaux_langues_non_references:
            profil.langues = ", ".join(
                [
                    f"{next(term.libelle for term in self.langue_terms if term.code == code)} "
                    f"({libelles_niveaux.get(niveau, niveau)})"
                    for code, niveau in self._niveaux_langues.items()
                    if code != "autre" and any(term.code == code for term in self.langue_terms)
                ]
                + ([f"{profil.langue_autre_nom} ({libelles_niveaux.get(self._niveaux_langues['autre'], self._niveaux_langues['autre'])})"]
                   if self._niveaux_langues.get("autre") and profil.langue_autre_nom else [])
            )
        if not codes_inconnus:
            profil.domaines_expertise = ", ".join(
                [termes_expertise[code].libelle for code in codes_tries]
                + ([profil.domaines_autres] if profil.domaines_autres else [])
            )[:500]

        # Un profil validé que l'on enregistre sans rien changer reste validé.
        soumettre = not etait_valide or revalidation
        if profil.reglement_version_acceptee != reglement.VERSION or revalidation or not etait_valide:
            profil.reglement_accepte_le = timezone.now()
            profil.reglement_version_acceptee = reglement.VERSION

        self.revalidation_declenchee = etait_valide and revalidation

        # Enregistrer le dossier vaut vérification: les rappels repartent de zéro.
        profil.profil_verifie_le = timezone.now()
        profil.nb_rappels = 0
        profil.dernier_rappel_le = None

        # Diplômes ou expérience modifiés: le Bureau doit décider à nouveau de l'éligibilité.
        champs_eligibilite_modifies = set(self.changed_data) & set(self.CHAMPS_ELIGIBILITE)

        # Choix de publication: facultatif, sans effet sur la validation.
        profil.definir_publication(self.cleaned_data.get("publier_profil", False), enregistrer=False)

        if commit:
            profil.full_clean()
            profil.save()
            expertise_lignes = [
                {
                    "expertise": termes_expertise[code],
                    "niveau_declare": self.cleaned_data[f"niveau_expertise_{termes_expertise[code].pk}"],
                    "annees_experience": self.cleaned_data.get(
                        f"annees_expertise_{termes_expertise[code].pk}"
                    ),
                }
                for code in codes_tries
            ]
            termes_langues = {term.code: term for term in self.langue_terms}
            langue_lignes = [
                {"langue": termes_langues[code], "niveau_declare": niveau}
                for code, niveau in self._niveaux_langues.items()
                if code in termes_langues
            ]
            secteurs = list(self.cleaned_data.get("secteurs_structures", []))
            zones = list(self.cleaned_data.get("zones_structurees", []))
            synchroniser_declarations_consultant(
                profil,
                user,
                expertises=expertise_lignes,
                langues=langue_lignes,
                secteurs=secteurs,
                zones=zones,
            )
            if champs_eligibilite_modifies and profil.eligibilite_decision != "NON_EVALUEE":
                libelles = [self.fields[nom].label for nom in self.CHAMPS_ELIGIBILITE if nom in champs_eligibilite_modifies]
                motif = "Réévaluation demandée après modification par le consultant : " + ", ".join(libelles)
                profil.reinitialiser_eligibilite(motif=motif, par=user)
            if soumettre and profil.statut != "SOUMIS":
                from workflow.transitions import transition_status
                transition_status(profil, "SOUMIS", actor=user, reason="Soumission du profil consultant")
        return profil


class DecisionEligibiliteForm(forms.Form):
    decision = forms.ChoiceField(choices=[
        choix for choix in ConsultantProfile.ELIGIBILITE_DECISION if choix[0] != "NON_EVALUEE"
    ])
    commentaire = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}))
    date_decision = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    auteur_decision = forms.CharField(required=False, max_length=255)


class ConsultantDisponibiliteForm(ModelForm):
    """Disponibilité: se change librement, sans revalidation."""

    class Meta:
        model = ConsultantProfile
        fields = ["statut_professionnel", "est_disponible", "publication_publique"]
        labels = {
            "statut_professionnel": "Situation actuelle",
            "est_disponible": "Visible dans le roster et disponible pour de nouvelles missions",
            "publication_publique": "Montrer mon nom, mon prénom et ma photo aux pourvoyeurs d'emploi connectés",
        }

    def save(self, commit=True):
        profil = super().save(commit=False)
        profil.definir_publication(self.cleaned_data["publication_publique"], enregistrer=False)
        if commit:
            profil.save()
        return profil

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["statut_professionnel"].widget.attrs["class"] = "select select-bordered w-full"
        self.fields["est_disponible"].widget.attrs["class"] = "toggle toggle-success"
        self.fields["publication_publique"].widget.attrs["class"] = "toggle toggle-success"
