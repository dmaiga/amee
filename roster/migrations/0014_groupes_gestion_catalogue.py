from django.db import migrations


GROUP_PERMISSIONS = {
    "Gestionnaire du catalogue des profils": (
        ("catalogproposal", "view_profile_catalog", "Peut consulter le catalogue des profils"),
        ("catalogproposal", "manage_profile_catalog", "Peut gérer le catalogue des profils"),
    ),
    "Réviseur des propositions du catalogue": (
        ("catalogproposal", "view_profile_catalog", "Peut consulter le catalogue des profils"),
        ("catalogproposal", "review_catalog_proposals", "Peut examiner les propositions du catalogue"),
    ),
    "Réviseur des déclarations consultant": (
        (
            "consultantexpertise",
            "review_consultant_profile_data",
            "Peut examiner les déclarations du profil consultant",
        ),
    ),
}


def create_catalogue_groups(apps, schema_editor):
    alias = schema_editor.connection.alias
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")
    GroupPermission = Group.permissions.through

    for nom_groupe, permissions in GROUP_PERMISSIONS.items():
        groupe, _ = Group.objects.using(alias).get_or_create(name=nom_groupe)
        for modele, codename, name in permissions:
            content_type, _ = ContentType.objects.using(alias).get_or_create(
                app_label="roster", model=modele
            )
            permission, _ = Permission.objects.using(alias).get_or_create(
                content_type_id=content_type.pk,
                codename=codename,
                defaults={"name": name},
            )
            GroupPermission.objects.using(alias).get_or_create(
                group_id=groupe.pk,
                permission_id=permission.pk,
            )


class Migration(migrations.Migration):
    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
        ("roster", "0013_etat_retrait_declarations_et_permission_revue"),
    ]

    operations = [
        migrations.RunPython(create_catalogue_groups, migrations.RunPython.noop),
    ]
