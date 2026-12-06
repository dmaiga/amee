import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("domaine", models.CharField(choices=[("TRESORERIE", "Trésorerie"), ("ADHESION", "Adhésion"), ("ROSTER", "Roster consultant")], max_length=16)),
                ("action", models.CharField(max_length=48)),
                ("objet_type", models.CharField(max_length=100)),
                ("objet_id", models.CharField(max_length=64)),
                ("instantane", models.JSONField(default=dict)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("motif", models.TextField(blank=True)),
                ("cree_le", models.DateTimeField(default=django.utils.timezone.now, editable=False)),
                ("acteur", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="evenements_audit", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ("-cree_le", "-pk"),
                "permissions": [("view_financial_audit", "Peut consulter l’audit financier")],
            },
        ),
        migrations.AddIndex(model_name="auditevent", index=models.Index(fields=["domaine", "cree_le"], name="audit_domain_date_idx")),
        migrations.AddIndex(model_name="auditevent", index=models.Index(fields=["objet_type", "objet_id"], name="audit_object_idx")),
    ]
