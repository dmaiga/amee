import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """La vidéo devient un contenu indépendant: renommage, galerie facultative, titre/description, publication."""

    dependencies = [
        ("cms", "0010_video_couverture"),
    ]

    operations = [
        migrations.RenameModel(old_name="GalleryVideo", new_name="Video"),
        migrations.AlterField(
            model_name="video",
            name="gallery",
            field=models.ForeignKey(
                blank=True, help_text="Facultatif : range la vidéo dans une galerie", null=True,
                on_delete=django.db.models.deletion.SET_NULL, related_name="videos", to="cms.gallery",
                verbose_name="Galerie",
            ),
        ),
        migrations.AddField(
            model_name="video",
            name="description",
            field=models.TextField(blank=True, verbose_name="Description"),
        ),
        migrations.AddField(
            model_name="video",
            name="publie",
            field=models.BooleanField(default=True, verbose_name="Publiée"),
        ),
    ]
