from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("organizations", "0002_alter_organization_logo"),
    ]

    operations = [
        migrations.AddField(
            model_name="organization",
            name="date_affiliation_verifiee",
            field=models.BooleanField(default=False),
        ),
    ]
