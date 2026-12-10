from django.db import migrations, models


def convertir(apps, schema_editor):
    """Les brouillons de mise en avant gardaient deux listes (articles, offres) : une seule liste « type:id » désormais."""
    Edition = apps.get_model("web_public", "EditionNewsletter")
    for edition in Edition.objects.exclude(origine="AUTO"):
        edition.contenus_choisis = (
            [f"article:{i}" for i in edition.articles_choisis] + [f"offre:{i}" for i in edition.offres_choisies]
        )
        edition.save(update_fields=["contenus_choisis"])


class Migration(migrations.Migration):
    dependencies = [("web_public", "0018_spam_expediteurs_bloques")]
    operations = [
        migrations.AddField("editionnewsletter", "contenus_choisis", models.JSONField(blank=True, default=list)),
        migrations.RunPython(convertir, migrations.RunPython.noop),
        migrations.RemoveField("editionnewsletter", "articles_choisis"),
        migrations.RemoveField("editionnewsletter", "offres_choisies"),
    ]
