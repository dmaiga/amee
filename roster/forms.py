from django import forms
from django.db import transaction
from django.db.models import Q
from django.forms import ModelForm
from roster import referentiel
from roster import reglement
from roster.models import (
    Certification,
    ConsultantExpertise,
    ConsultantProfile,
    ConsultantCertification,
    ConsultantExperience,
    ProfileDataHistory,
    _snapshot_instance,
    Expertise,
    Langue,
    SecteurActivite,
    ZoneGeographique,
)
from roster.services.profil import synchroniser_declarations_consultant
from django.core.exceptions import ValidationError
from django.conf import settings
from django.utils import timezone
from theme.widgets import ListeEtiquettes


class ConsultantCvForm(forms.ModelForm):
    """Remplacement du CV du profil, à tout moment, sans nouvelle validation."""

    class Meta:
        model = ConsultantProfile
        fields = ["cv_public"]
        widgets = {"cv_public": forms.FileInput()}
        labels = {"cv_public": "Nouveau CV"}
        help_texts = {"cv_public": "PDF ou Word. Il remplace votre CV actuel; il sera transmis aux pourvoyeurs après votre accord."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["cv_public"].required = True


class ConsultantCertificationForm(forms.ModelForm):
    """Une ligne de certification : choisie dans la liste commune, ou écrite avec « Autre certification ».

    Les certifications ne sont liées à aucun domaine (docs/conception/candidature-consultant.md).
    Le champ `certification_choix` porte le choix (identifiant d'une certification, ou `autre`) ; le lien avec le
    catalogue (`certification`) et l'intitulé sont déduits dans `clean()`.
    """

    AUTRE = "autre"
    certification_choix = forms.ChoiceField(label="Certification ou qualification", choices=())

    class Meta:
        model = ConsultantCertification
        fields = (
            "intitule", "organisme", "date_obtention", "date_expiration",
            "reference_verification", "preuve", "partage_pourvoyeur",
        )
        widgets = {
            "date_obtention": forms.DateInput(attrs={"type": "date"}),
            "date_expiration": forms.DateInput(attrs={"type": "date"}),
            "preuve": forms.ClearableFileInput(),
            "partage_pourvoyeur": forms.CheckboxInput(),
        }
        labels = {
            "intitule": "Précisez la certification",
            "organisme": "Organisme émetteur",
            "date_obtention": "Date d’obtention",
            "date_expiration": "Date d’expiration (facultatif)",
            "reference_verification": "Lien de vérification (facultatif)",
            "preuve": "Justificatif privé (facultatif)",
            "partage_pourvoyeur": "Autoriser l’affichage de ce titre aux pourvoyeurs",
        }
        help_texts = {
            "intitule": "Écrivez l’intitulé si votre certification ne figure pas dans la liste.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        deja_choisie = [self.instance.certification_id] if self.instance.certification_id else []
        self._termes = {
            str(terme.pk): terme
            for terme in Certification.objects.filter(Q(est_actif=True) | Q(pk__in=deja_choisie)).order_by("ordre", "libelle")
        }
        self.fields["certification_choix"].choices = (
            [("", "Choisir dans la liste…")]
            + [(pk, terme.libelle) for pk, terme in self._termes.items()]
            + [(self.AUTRE, "Autre certification…")]
        )
        if self.instance.pk:
            self.initial["certification_choix"] = (
                str(self.instance.certification_id) if self.instance.certification_id else self.AUTRE
            )
        self.fields["intitule"].required = False
        self.fields["partage_pourvoyeur"].initial = self.instance.partage_pourvoyeur

    def clean(self):
        cleaned = super().clean()
        choix = cleaned.get("certification_choix")
        if choix in self._termes:
            terme = self._termes[choix]
            self.instance.certification = terme
            cleaned["intitule"] = terme.libelle
            cleaned["organisme"] = cleaned.get("organisme") or terme.organisme
        elif choix == self.AUTRE:
            self.instance.certification = None
            if not (cleaned.get("intitule") or "").strip():
                self.add_error("intitule", "Précisez l'intitulé de votre certification.")
        return cleaned


class ConsultantExperienceForm(forms.ModelForm):
    class Meta:
        model = ConsultantExperience
        fields = (
            "titre_role", "resume_partageable", "date_debut", "date_fin",
            "secteurs", "expertises", "zones", "employeur_client_prive", "preuve", "partage_pourvoyeur",
        )
        widgets = {
            "resume_partageable": forms.Textarea(attrs={"rows": 3}),
            "date_debut": forms.DateInput(attrs={"type": "date"}),
            "date_fin": forms.DateInput(attrs={"type": "date"}),
            "secteurs": forms.CheckboxSelectMultiple(),
            "expertises": forms.CheckboxSelectMultiple(),
            "zones": forms.CheckboxSelectMultiple(),
            "preuve": forms.ClearableFileInput(),
            "partage_pourvoyeur": forms.CheckboxInput(),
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
            "partage_pourvoyeur": "Autoriser le partage du résumé avec les pourvoyeurs",
        }
        help_texts = {
            "employeur_client_prive": "Cette information n’est jamais affichée aux pourvoyeurs.",
            "resume_partageable": "N’indiquez pas de nom de client ni d’information confidentielle ici.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("secteurs", "expertises", "zones"):
            field = self.fields[name]
            # Une expérience pas encore enregistrée n'a pas de relation à lire (ValueError sinon).
            ids_existants = getattr(self.instance, name).values_list("pk", flat=True) if self.instance.pk else []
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
# Dans la candidature : aucune ligne imposée, le candidat en ajoute autant qu'il en a.
ConsultantCertificationLigneFormSet = forms.modelformset_factory(
    ConsultantCertification,
    form=ConsultantCertificationForm,
    extra=0,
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


class LangueDeclarationForm(forms.Form):
    """Une ligne du formset répétable « langues parlées » : pas de valeur pré-remplie.

    Le niveau se choisit en mots simples (débutant, moyen, courant, maîtrise). Le nom de la langue n'est demandé
    que pour « Autre langue ».
    """

    langue = forms.ChoiceField(label="Langue", choices=())
    niveau = forms.ChoiceField(label="Niveau", choices=[("", "Choisir…")] + referentiel.NIVEAUX_LANGUE)
    nom_autre = forms.CharField(label="Nom de la langue", required=False, max_length=60)

    def __init__(self, *args, langue_choices=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["langue"].choices = langue_choices

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("langue") == "autre" and not cleaned.get("nom_autre"):
            self.add_error("nom_autre", "Indiquez le nom de cette autre langue.")
        return cleaned


LangueFormSet = forms.formset_factory(LangueDeclarationForm, extra=0, can_delete=True)


class ConsultantApplicationForm(ModelForm):
    """Formulaire d'intégration au roster.

    Les modifications ordinaires ne relancent pas la validation initiale du profil.
    Le Bureau peut demander un réexamen explicite si un changement le justifie.
    """

    mots_cles = forms.MultipleChoiceField(
        label="Domaines d'expertise principaux",
        choices=(),
        required=False,  # un domaine écrit en « Autre » suffit : la règle est contrôlée dans clean()
        widget=ListeEtiquettes(maximum=referentiel.MAX_MOTS_CLES, autre="id_domaines_autres"),
        help_text=f"Choisissez jusqu'à {referentiel.MAX_MOTS_CLES} domaines dans la liste. S'il en manque un, choisissez « Autre ».",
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
            # ===== FORMATION ET ELIGIBILITE (dernier diplôme obtenu) =====
            "diplome_principal_niveau",
            "diplome_principal_intitule",
            "diplome_principal_environnement",
            "annee_diplome_principal",

            # ===== PROFIL CONSULTANT =====
            "titre_professionnel",
            "resume_public",
            "annees_experience_ees",
            "niveau_seniorite",
            "secteurs_autres",
            "zones_autres",
            "statut_professionnel",
            "domaines_autres",

            "cv_public",
             
            "lien_linkedin",
            "email_professionnel",
            "telephone_professionnel",
        ]

        widgets = {
            "cv_public": forms.FileInput(),
            "resume_public": forms.Textarea(attrs={"rows": 4}),
        }

    # ==================================================
    # DAISYUI AUTO STYLING
    # ==================================================
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Un seul CV dans le profil (`cv_public`), repris comme CV partageable. Un profil déjà validé qui n'a que
        # l'ancien CV d'évaluation n'est pas bloqué : il pourra déposer son CV quand il le souhaite.
        deja_un_cv = bool(self.instance.cv_public or (self.instance.date_validation and self.instance.cv_document))
        self.fields["cv_public"].required = not deja_un_cv
        self.fields["cv_public"].label = "Mon CV"
        self.fields["cv_public"].help_text = (
            "Il sera transmis aux pourvoyeurs après votre accord. Vous pourrez le remplacer à tout moment, "
            "sans repasser par une validation. PDF ou Word."
        )
        for nom in ("annees_experience_ees", "diplome_principal_niveau", "diplome_principal_intitule", "annee_diplome_principal"):
            self.fields[nom].required = True
        self._preparer_expertises()
        self._preparer_langues()
        self._preparer_secteurs_zones()
        self._preparer_domaines_autres()
        self._preremplir_depuis_l_adhesion()
        # Une nouvelle soumission exige un choix explicite ; aucune case précochée.
        self.fields["accepte_reglement"].initial = False
        if self.instance.pk:
            self.fields["publier_profil"].initial = self.instance.publication_publique

        self.fields["resume_public"].widget.attrs["placeholder"] = \
            "Décrivez brièvement votre parcours et vos points forts en quelques lignes..."
        self.fields["resume_public"].label = "Présentation"
        self.fields["niveau_seniorite"].label = "Niveau de séniorité"
        self.fields["statut_professionnel"].label = "Situation actuelle"

    # ==================================================
    # VALIDATION METIER
    # ==================================================
 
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
                if relation.statut_declaration != "RETIRE":
                    initial_codes.append(term.code)
            elif term.code in codes_legacy:
                initial_codes.append(term.code)
        initial_codes.extend(self.codes_expertises_legacy_inconnus)
        self.fields["mots_cles"].initial = initial_codes
        self.current_expertise_codes = set(relation_par_code)
        # Le niveau et les années déjà déclarés par domaine sont conservés, mais ne sont plus demandés.
        self._relations_expertise = relation_par_code

    def _preparer_domaines_autres(self):
        self.fields["domaines_autres"].label = "Précisez le ou les domaines"
        self.fields["domaines_autres"].widget = forms.Textarea(attrs={"rows": 2})
        self.fields["domaines_autres"].help_text = "Un domaine par ligne. L'équipe de gestion lit ces mentions pour compléter la liste."

    def _preparer_langues(self):
        """Formset répétable, sans ligne pré-remplie : l'utilisateur ajoute les langues qu'il parle réellement."""
        niveaux = self.instance.langues_niveaux or {}
        # Les niveaux déjà déclarés sont conservés, mais ne sont plus demandés.
        self._niveaux_existants = {relation.langue.code: relation.niveau_declare for relation in
                                   (self.instance.langues_structurees.select_related("langue") if self.instance.pk else [])}
        relations = list(self.instance.langues_structurees.select_related("langue")) if self.instance.pk else []
        relation_ids = [relation.langue_id for relation in relations]
        self.langue_terms = list(
            Langue.objects.filter(Q(est_actif=True) | Q(pk__in=relation_ids)).order_by("ordre", "libelle")
        )
        codes_references = {term.code for term in self.langue_terms}
        self.niveaux_langues_non_references = {
            code: niveau for code, niveau in niveaux.items()
            if code != "autre" and code not in codes_references
        }
        langue_choices = [(term.code, term.libelle) for term in self.langue_terms] + [("autre", "Autre langue")]

        initial = [
            {"langue": relation.langue.code, "niveau": referentiel.niveau_simple(relation.niveau_declare)}
            for relation in relations
            if relation.statut_declaration != "RETIRE"
        ]
        if niveaux.get("autre"):
            initial.append({
                "langue": "autre",
                "niveau": referentiel.niveau_simple(niveaux["autre"]),
                "nom_autre": self.instance.langue_autre_nom,
            })

        prefix = f"{self.prefix}-langues" if self.prefix else "langues"
        self.langues_formset = LangueFormSet(
            self.data if self.is_bound else None,
            initial=initial,
            prefix=prefix,
            form_kwargs={"langue_choices": langue_choices},
        )

    def _preparer_secteurs_zones(self):
        relations_secteurs = list(self.instance.secteurs_structures.select_related("secteur")) if self.instance.pk else []
        ids_secteurs = [relation.secteur_id for relation in relations_secteurs]
        self.secteur_terms = list(
            SecteurActivite.objects.filter(Q(est_actif=True) | Q(pk__in=ids_secteurs)).order_by("ordre", "libelle")
        )
        secteur_ids_selectionnes = [
            relation.secteur_id for relation in relations_secteurs if relation.statut_declaration != "RETIRE"
        ]
        self.fields["secteurs_structures"] = forms.ModelMultipleChoiceField(
            label="Secteurs d’expérience",
            queryset=SecteurActivite.objects.filter(pk__in=[term.pk for term in self.secteur_terms]),
            required=False,
            initial=secteur_ids_selectionnes,
            widget=ListeEtiquettes(autre="id_secteurs_autres"),
            help_text="Choisissez vos secteurs d'expérience. S'il en manque un, choisissez « Autre ».",
        )
        self.fields["secteurs_autres"].label = "Précisez le ou les secteurs"
        self.fields["secteurs_autres"].widget = forms.Textarea(attrs={"rows": 2})
        self.fields["secteurs_autres"].help_text = "Un secteur par ligne. L'équipe de gestion lit ces mentions pour compléter la liste."

        relations_zones = list(self.instance.zones_structurees.select_related("zone")) if self.instance.pk else []
        ids_zones = [relation.zone_id for relation in relations_zones]
        self.zone_terms = list(
            ZoneGeographique.objects.filter(Q(est_actif=True) | Q(pk__in=ids_zones)).order_by("ordre", "libelle")
        )
        zones_ids_selectionnees = [
            relation.zone_id for relation in relations_zones if relation.statut_declaration != "RETIRE"
        ]
        self.fields["zones_structurees"] = forms.ModelMultipleChoiceField(
            label="Zones géographiques d’expérience",
            queryset=ZoneGeographique.objects.filter(pk__in=[term.pk for term in self.zone_terms]),
            required=False,
            initial=zones_ids_selectionnees,
            widget=ListeEtiquettes(autre="id_zones_autres"),
            help_text="Choisissez les pays, régions ou zones où vous avez travaillé. S'il en manque, choisissez « Autre ».",
        )
        self.fields["zones_autres"].label = "Précisez le ou les pays, régions ou zones"
        self.fields["zones_autres"].widget = forms.Textarea(attrs={"rows": 2})
        self.fields["zones_autres"].help_text = "Un pays, une région ou une zone par ligne. L'équipe de gestion lit ces mentions pour compléter la liste."

    def clean_secteurs_autres(self):
        return "\n".join(dict.fromkeys(" ".join(ligne.split()) for ligne in self.cleaned_data.get("secteurs_autres", "").splitlines() if ligne.strip()))

    def clean_zones_autres(self):
        return "\n".join(dict.fromkeys(" ".join(ligne.split()) for ligne in self.cleaned_data.get("zones_autres", "").splitlines() if ligne.strip()))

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
        langue_autre_nom = ""
        if self.langues_formset.is_valid():
            codes_vus = set()
            for ligne in self.langues_formset:
                if ligne.cleaned_data.get("DELETE"):
                    continue
                code = ligne.cleaned_data.get("langue")
                niveau = ligne.cleaned_data.get("niveau")
                if not code or not niveau:
                    continue
                if code in codes_vus:
                    ligne.add_error("langue", "Cette langue a déjà été ajoutée.")
                    continue
                codes_vus.add(code)
                # Un ancien niveau (CECRL) qui correspond au même mot simple est conservé tel quel.
                ancien = self._niveaux_existants.get(code) or (self.instance.langues_niveaux or {}).get(code, "")
                niveaux[code] = ancien if ancien and referentiel.niveau_simple(ancien) == niveau else niveau
                if code == "autre":
                    langue_autre_nom = ligne.cleaned_data.get("nom_autre", "")
            if not niveaux:
                self.add_error(None, "Ajoutez au moins une langue parlée.")
        else:
            self.add_error(None, "Vérifiez les langues renseignées : chaque ligne doit avoir une langue et un niveau.")
        self._niveaux_langues = niveaux
        self._langue_autre_nom = langue_autre_nom

        # Un domaine de la liste, ou un domaine écrit en « Autre », suffit.
        if not cleaned.get("mots_cles") and not (cleaned.get("domaines_autres") or "").strip():
            self.add_error("mots_cles", "Choisissez au moins un domaine d'expertise, ou précisez-le avec « Autre ».")
        for nom, terms in (("secteurs_structures", self.secteur_terms), ("zones_structurees", self.zone_terms)):
            selection = cleaned.get(nom) or []
            ids_actifs_ou_existants = {term.pk for term in terms}
            if any(terme.pk not in ids_actifs_ou_existants for terme in selection):
                self.add_error(nom, "La sélection contient une entrée qui n’est plus disponible.")
        return cleaned

    def _clean_annee(self, nom):
        annee = self.cleaned_data.get(nom)
        if annee is not None and not 1950 <= annee <= timezone.now().year:
            raise ValidationError(f"Indiquez une année entre 1950 et {timezone.now().year}.")
        return annee

    def clean_annee_diplome_principal(self):
        return self._clean_annee("annee_diplome_principal")

    def clean_annees_experience_ees(self):
        annees = self.cleaned_data.get("annees_experience_ees")
        if annees is not None and annees > 60:
            raise ValidationError("Indiquez un nombre d'années plausible.")
        return annees

    # ==================================================
    # SAVE
    # ==================================================
    @transaction.atomic
    def save(self, user, commit=True):
        profil = self.instance
        etait_valide = profil.statut == "VALIDE"
        champs_modifies = set(self.changed_data) - {"accepte_reglement"}
        langues_modifiees = self.langues_formset.has_changed()
        modification_apres_validation = bool(profil.date_validation and (champs_modifies or langues_modifiees))
        etat_avant = {}
        if modification_apres_validation and profil.pk:
            profil_initial = ConsultantProfile.objects.get(pk=profil.pk)
            etat_avant = _snapshot_instance(profil_initial)

        profil = super().save(commit=False)
        profil.user = user
        profil.langue_autre_nom = self._langue_autre_nom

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
        if not self.niveaux_langues_non_references:
            libelles = {term.code: term.libelle for term in self.langue_terms}

            def avec_niveau(nom, code):
                niveau = referentiel.libelle_niveau(self._niveaux_langues.get(code, ""))
                return f"{nom} ({niveau})" if niveau else nom

            noms = [avec_niveau(libelles[code], code) for code in self._niveaux_langues if code in libelles]
            if "autre" in self._niveaux_langues and profil.langue_autre_nom:
                noms.append(avec_niveau(profil.langue_autre_nom, "autre"))
            profil.langues = ", ".join(noms)
        if not codes_inconnus:
            profil.domaines_expertise = ", ".join(
                [termes_expertise[code].libelle for code in codes_tries]
                + ([profil.domaines_autres] if profil.domaines_autres else [])
            )[:500]

        # Un profil validé que l'on enregistre sans rien changer reste validé.
        soumettre = not etait_valide
        if profil.reglement_version_acceptee != reglement.VERSION or not etait_valide:
            profil.reglement_accepte_le = timezone.now()
            profil.reglement_version_acceptee = reglement.VERSION

        # Choix de publication: facultatif, sans effet sur la validation.
        profil.definir_publication(self.cleaned_data.get("publier_profil", False), enregistrer=False)

        if modification_apres_validation:
            profil.profil_modifie_le = timezone.now()
            profil.profil_modifie_par = user

        if commit:
            profil.full_clean()
            profil.save()
            if modification_apres_validation:
                ProfileDataHistory.enregistrer(
                    profil,
                    "MODIFICATION_PROFIL",
                    acteur=user,
                    motif="Le consultant a modifié son profil après validation. Le statut reste inchangé.",
                    etat_avant=etat_avant,
                )
            # Niveau et années par domaine ne sont plus demandés : les valeurs déjà déclarées sont conservées.
            expertise_lignes = [
                {
                    "expertise": termes_expertise[code],
                    "niveau_declare": getattr(self._relations_expertise.get(code), "niveau_declare", ""),
                    "annees_experience": getattr(self._relations_expertise.get(code), "annees_experience", None),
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
