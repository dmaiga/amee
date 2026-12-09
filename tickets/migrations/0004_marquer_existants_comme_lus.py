from django.db import migrations
from django.utils import timezone


def marquer_comme_lus(apps, schema_editor):
    """Les tickets existants sont réputés lus : seules les réponses reçues après la mise en service allument la pastille."""
    Ticket = apps.get_model("tickets", "Ticket")
    Ticket.objects.using(schema_editor.connection.alias).filter(lu_par_utilisateur_le__isnull=True).update(
        lu_par_utilisateur_le=timezone.now()
    )


class Migration(migrations.Migration):
    dependencies = [("tickets", "0003_lu_par_utilisateur")]
    operations = [migrations.RunPython(marquer_comme_lus, migrations.RunPython.noop)]
