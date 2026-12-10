from django.db import migrations

from amee.texte import adoucir_majuscules

MODELES = ("Article", "Opportunity", "Resource", "Gallery", "Photo", "Video")


def adoucir(apps, schema_editor):
    """Titres écrits tout en majuscules : première lettre seulement, sigles et noms propres conservés."""
    for nom in MODELES:
        modele = apps.get_model("cms", nom)
        champs = [
            f.attname for f in modele._meta.concrete_fields
            if f.attname in ("title", "titre") or f.attname.startswith("titre_")
        ]
        for objet in modele._base_manager.all().iterator():
            changes = {}
            for champ in champs:
                valeur = getattr(objet, champ, None)
                if isinstance(valeur, str) and adoucir_majuscules(valeur) != valeur:
                    changes[champ] = adoucir_majuscules(valeur)
            if changes:
                modele._base_manager.filter(pk=objet.pk).update(**changes)


class Migration(migrations.Migration):
    dependencies = [("cms", "0016_normaliser_textes")]
    operations = [migrations.RunPython(adoucir, migrations.RunPython.noop)]
