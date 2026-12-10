from django.db import migrations, models

from amee.texte import normaliser_texte

MODELES = ("Article", "Opportunity", "Resource", "Gallery", "Photo", "Video", "PhotoTag")


def normaliser(apps, schema_editor):
    """Remet en lettres ordinaires les titres et textes « en gras » copiés d'un réseau social."""
    for nom in MODELES:
        modele = apps.get_model("cms", nom)
        champs = [
            f for f in modele._meta.concrete_fields
            if isinstance(f, (models.CharField, models.TextField)) and not f.primary_key
        ]
        for objet in modele._base_manager.all().iterator():
            changes = {}
            for f in champs:
                valeur = getattr(objet, f.attname, None)
                if isinstance(valeur, str):
                    propre = normaliser_texte(valeur)
                    if propre != valeur:
                        changes[f.attname] = propre
            if changes:
                modele._base_manager.filter(pk=objet.pk).update(**changes)


class Migration(migrations.Migration):
    dependencies = [("cms", "0015_galerie_une_aide")]
    operations = [migrations.RunPython(normaliser, migrations.RunPython.noop)]
