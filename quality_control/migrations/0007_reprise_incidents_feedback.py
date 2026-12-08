from django.db import migrations


def feedback_vers_signalements(apps, schema_editor):
    """Chaque incident déclaré via la case du feedback devient un signalement, avec sa description."""
    IncidentReview = apps.get_model("quality_control", "IncidentReview")
    Signalement = apps.get_model("quality_control", "Signalement")
    JournalIncident = apps.get_model("quality_control", "JournalIncident")

    for incident in IncidentReview.objects.filter(signalement__isnull=True, feedback__isnull=False).select_related("feedback"):
        feedback = incident.feedback
        signalement = Signalement.objects.create(
            contact_request_id=incident.contact_request_id,
            auteur_id=feedback.pourvoyeur_id,
            cible_id=incident.cible_id,
            categorie="AUTRE",
            description=(feedback.description_incident or "").strip()
            or "Signalement saisi avant la refonte, sans description.",
        )
        Signalement.objects.filter(pk=signalement.pk).update(cree_le=feedback.cree_le)
        incident.signalement_id = signalement.pk
        incident.save(update_fields=["signalement"])
        JournalIncident.objects.create(
            incident=incident, acteur=None, action="RECEPTION",
            detail="Repris de l'ancienne case « incident » du feedback",
        )


class Migration(migrations.Migration):

    dependencies = [
        ("quality_control", "0006_alter_incidentreview_contact_request_and_more"),
    ]

    operations = [
        migrations.RunPython(feedback_vers_signalements, migrations.RunPython.noop),
    ]
