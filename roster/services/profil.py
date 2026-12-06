from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from roster.models import (
    ConsultantExpertise,
    ConsultantCertification,
    ConsultantExperience,
    ConsultantLangue,
    ConsultantProfile,
    ConsultantSecteur,
    ConsultantZoneGeographique,
    ProfileDataHistory,
    _snapshot_instance,
)


def _retirer_declaration(declaration, *, acteur, motif):
    avant = _snapshot_instance(declaration)
    declaration.statut_declaration = "RETIRE"
    declaration.partage_client = False
    declaration.declare_par = acteur
    declaration.declare_le = timezone.now()
    declaration.save(update_fields=[
        "statut_declaration", "partage_client", "declare_par", "declare_le", "mis_a_jour_le",
    ])
    ProfileDataHistory.enregistrer(
        declaration,
        "MODIFICATION_DECLARATION",
        acteur=acteur,
        motif=motif,
        etat_avant=avant,
    )
    return True


def _synchroniser_ligne(
    modele,
    profil,
    champ_reference,
    terme,
    acteur,
    champs_declares,
    motif_creation,
    motif_modification,
):
    relation = modele.objects.filter(profil=profil, **{champ_reference: terme}).first()
    if relation is None:
        relation = modele(
            profil=profil,
            **{champ_reference: terme},
            **champs_declares,
            origine="CONSULTANT",
            declare_par=acteur,
            partage_client=True,
        )
        relation.full_clean()
        relation.save()
        ProfileDataHistory.enregistrer(
            relation, "CREATION_DECLARATION", acteur=acteur, motif=motif_creation
        )
        return True

    etait_retiree = relation.statut_declaration == "RETIRE"
    changes = etait_retiree or any(
        getattr(relation, champ) != valeur for champ, valeur in champs_declares.items()
    )
    if not changes:
        return False

    avant = _snapshot_instance(relation)
    for champ, valeur in champs_declares.items():
        setattr(relation, champ, valeur)
    relation.origine = "CONSULTANT"
    relation.declare_par = acteur
    relation.declare_le = timezone.now()
    if etait_retiree:
        relation.statut_declaration = "ACTIF"
        relation.partage_client = True
    relation.full_clean()
    relation.save()
    ProfileDataHistory.enregistrer(
        relation, "MODIFICATION_DECLARATION", acteur=acteur,
        motif=motif_modification, etat_avant=avant,
    )
    return True


@transaction.atomic
def synchroniser_declarations_consultant(
    profil, acteur, expertises, langues, secteurs=(), zones=()
):
    """Synchronise les référentiels déclarés; l’historique conserve retrait et révision."""
    if profil.pk is None:
        raise ValidationError("Enregistrez le profil consultant avant ses déclarations.")
    if not acteur or profil.user_id != acteur.pk:
        raise ValidationError("Les déclarations doivent être enregistrées par le consultant propriétaire.")

    ConsultantProfile.objects.select_for_update().get(pk=profil.pk)
    changements = False

    expertises = list(expertises)
    langues = list(langues)
    secteurs = list(secteurs)
    zones = list(zones)
    if len({ligne["expertise"].pk for ligne in expertises}) != len(expertises):
        raise ValidationError("Une expertise ne peut apparaître qu’une fois dans le profil.")
    if len({ligne["langue"].pk for ligne in langues}) != len(langues):
        raise ValidationError("Une langue ne peut apparaître qu’une fois dans le profil.")
    if len({terme.pk for terme in secteurs}) != len(secteurs):
        raise ValidationError("Un secteur ne peut apparaître qu’une fois dans le profil.")
    if len({terme.pk for terme in zones}) != len(zones):
        raise ValidationError("Une zone géographique ne peut apparaître qu’une fois dans le profil.")

    refs_expertises = {ligne["expertise"].pk for ligne in expertises}
    refs_langues = {ligne["langue"].pk for ligne in langues}
    refs_secteurs = {terme.pk for terme in secteurs}
    refs_zones = {terme.pk for terme in zones}
    relations_expertises = ConsultantExpertise.objects.filter(profil=profil).select_related("expertise")
    relations_langues = ConsultantLangue.objects.filter(profil=profil).select_related("langue")
    relations_secteurs = ConsultantSecteur.objects.filter(profil=profil).select_related("secteur")
    relations_zones = ConsultantZoneGeographique.objects.filter(profil=profil).select_related("zone")

    for relation in relations_expertises:
        if relation.expertise_id not in refs_expertises and relation.statut_declaration != "RETIRE":
            changements = _retirer_declaration(
                relation, acteur=acteur,
                motif="Le consultant a retiré cette expertise de son profil.",
            ) or changements
    for relation in relations_langues:
        if relation.langue_id not in refs_langues and relation.statut_declaration != "RETIRE":
            changements = _retirer_declaration(
                relation, acteur=acteur,
                motif="Le consultant a retiré cette langue de son profil.",
            ) or changements
    for relation in relations_secteurs:
        if relation.secteur_id not in refs_secteurs and relation.statut_declaration != "RETIRE":
            changements = _retirer_declaration(
                relation, acteur=acteur,
                motif="Le consultant a retiré ce secteur de son profil.",
            ) or changements
    for relation in relations_zones:
        if relation.zone_id not in refs_zones and relation.statut_declaration != "RETIRE":
            changements = _retirer_declaration(
                relation, acteur=acteur,
                motif="Le consultant a retiré cette zone de son profil.",
            ) or changements

    for ligne in expertises:
        term = ligne["expertise"]
        if not term.est_actif and not ConsultantExpertise.objects.filter(
            profil=profil, expertise=term
        ).exists():
            raise ValidationError("Une expertise retirée du catalogue ne peut pas être ajoutée.")
        changements = _synchroniser_ligne(
            ConsultantExpertise,
            profil,
            "expertise",
            term,
            acteur,
            {
                "niveau_declare": ligne["niveau_declare"],
                "annees_experience": ligne.get("annees_experience"),
            },
            "Déclaration depuis le formulaire consultant.",
            "Le consultant a modifié cette expertise.",
        ) or changements

    for ligne in langues:
        term = ligne["langue"]
        if not term.est_actif and not ConsultantLangue.objects.filter(profil=profil, langue=term).exists():
            raise ValidationError("Une langue retirée du catalogue ne peut pas être ajoutée.")
        changements = _synchroniser_ligne(
            ConsultantLangue,
            profil,
            "langue",
            term,
            acteur,
            {"niveau_declare": ligne["niveau_declare"]},
            "Déclaration depuis le formulaire consultant.",
            "Le consultant a modifié cette langue.",
        ) or changements

    for terme in secteurs:
        if not terme.est_actif and not ConsultantSecteur.objects.filter(profil=profil, secteur=terme).exists():
            raise ValidationError("Un secteur retiré ne peut pas être ajouté au profil.")
        changements = _synchroniser_ligne(
            ConsultantSecteur, profil, "secteur", terme, acteur, {},
            "Déclaration de secteur depuis le formulaire consultant.",
            "Le consultant a réactivé ce secteur dans son profil.",
        ) or changements

    for terme in zones:
        if not terme.est_actif and not ConsultantZoneGeographique.objects.filter(profil=profil, zone=terme).exists():
            raise ValidationError("Une zone retirée ne peut pas être ajoutée au profil.")
        changements = _synchroniser_ligne(
            ConsultantZoneGeographique, profil, "zone", terme, acteur, {},
            "Déclaration de zone depuis le formulaire consultant.",
            "Le consultant a réactivé cette zone dans son profil.",
        ) or changements

    if changements and profil.date_validation:
        profil.profil_modifie_le = timezone.now()
        profil.profil_modifie_par = acteur
        profil.save(update_fields=["profil_modifie_le", "profil_modifie_par"])
        ProfileDataHistory.enregistrer(
            profil,
            "MODIFICATION_PROFIL",
            acteur=acteur,
            motif="Le consultant a modifié ses expertises, langues, secteurs ou zones après validation.",
        )


@transaction.atomic
def sauvegarder_formsets_declarations(profil, acteur, formsets):
    """Enregistre les lignes répétables, leur retrait et leur historique en un lot atomique."""
    if profil.pk is None or profil.user_id != getattr(acteur, "pk", None):
        raise ValidationError("Les données répétables doivent être enregistrées par leur consultant propriétaire.")

    profil = ConsultantProfile.objects.select_for_update().get(pk=profil.pk)
    compte = 0
    for formset, modele in formsets:
        for form in formset.forms:
            cleaned = getattr(form, "cleaned_data", None)
            if not cleaned or (not form.instance.pk and not form.has_changed()):
                continue

            identifiant = cleaned.get("id")
            if identifiant and identifiant.profil_id != profil.pk:
                raise ValidationError("Une ligne appartient à un autre profil consultant.")

            supprimer = bool(cleaned.get("DELETE"))
            if supprimer and not identifiant:
                continue
            if not form.has_changed() and not supprimer:
                continue

            if identifiant:
                instance = modele.objects.select_for_update().get(pk=identifiant.pk, profil=profil)
                avant = _snapshot_declaration_repetable(instance)
                if supprimer:
                    if instance.statut_declaration != "RETIRE":
                        instance.statut_declaration = "RETIRE"
                        instance.partage_client = False
                        instance.declare_par = acteur
                        instance.declare_le = timezone.now()
                        instance.save(update_fields=[
                            "statut_declaration", "partage_client", "declare_par", "declare_le", "mis_a_jour_le",
                        ])
                        _enregistrer_historique_repetable(
                            instance, "MODIFICATION_DECLARATION", acteur=acteur,
                            motif="Le consultant a retiré cette ligne répétable.", etat_avant=avant,
                        )
                        compte += 1
                    continue
            else:
                instance = form.save(commit=False)
                instance.profil = profil
                instance.origine = "CONSULTANT"
                instance.declare_par = acteur
                instance.declare_le = timezone.now()
                avant = {}

            if not identifiant:
                instance.full_clean()
                instance.save()
                form.save_m2m()
                _enregistrer_historique_repetable(
                    instance, "CREATION_DECLARATION", acteur=acteur,
                    motif="Déclaration répétable depuis l’espace consultant.",
                )
                compte += 1
                continue

            instance = form.save(commit=False)
            instance.profil = profil
            instance.origine = "CONSULTANT"
            instance.declare_par = acteur
            instance.declare_le = timezone.now()
            instance.full_clean()
            instance.save()
            form.save_m2m()
            _enregistrer_historique_repetable(
                instance, "MODIFICATION_DECLARATION", acteur=acteur,
                motif="Le consultant a modifié une ligne répétable.",
                etat_avant=avant,
            )
            compte += 1
    if compte and profil.date_validation:
        profil.profil_modifie_le = timezone.now()
        profil.profil_modifie_par = acteur
        profil.save(update_fields=["profil_modifie_le", "profil_modifie_par"])
        _enregistrer_historique_repetable(
            profil, "MODIFICATION_PROFIL", acteur=acteur,
            motif="Le consultant a modifié des certifications ou expériences après validation.",
        )
    return compte


def _snapshot_declaration_repetable(instance):
    snapshot = _snapshot_instance(instance)
    if isinstance(instance, ConsultantExperience):
        snapshot.update({
            "secteurs_ids": list(instance.secteurs.order_by("pk").values_list("pk", flat=True)),
            "expertises_ids": list(instance.expertises.order_by("pk").values_list("pk", flat=True)),
            "zones_ids": list(instance.zones.order_by("pk").values_list("pk", flat=True)),
        })
    return snapshot


def _enregistrer_historique_repetable(instance, evenement, **kwargs):
    historique = ProfileDataHistory.enregistrer(instance, evenement, **kwargs)
    historique.etat_apres = _snapshot_declaration_repetable(instance)
    historique.save(update_fields=["etat_apres"])
    return historique
