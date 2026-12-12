"""Migration des comptes de gestion actuels vers le groupe de gestion (lot 21).

- les comptes dont le rôle est SUPERADMIN, BUREAU ou COMPTA gardent ce rôle de gestion ;
- les membres du Bureau en mandat (qui entraient jusqu'ici dans la gestion par leur siège) reçoivent le rôle BUREAU ;
- les superutilisateurs système sans rôle de gestion reçoivent SUPERADMIN.
Aucun e-mail, aucune modification de `User.role`.
"""
from django.db import migrations


def creer_acces(apps, schema_editor):
    User = apps.get_model("accounts", "User")
    Acces = apps.get_model("accounts", "AccesGestion")
    Mandat = apps.get_model("cms", "Mandat")
    BoardMembership = apps.get_model("cms", "BoardMembership")

    def accorder(user, role):
        Acces.objects.get_or_create(user=user, defaults={"role": role, "actif": True})

    for user in User.objects.filter(role__in=("SUPERADMIN", "BUREAU", "COMPTA")):
        accorder(user, user.role)
    for user in User.objects.filter(is_superuser=True):
        accorder(user, "SUPERADMIN")

    # Même règle que Mandat.mandat_du_bureau() : le mandat actif s'il a des membres, sinon le dernier qui en a.
    mandat = Mandat.objects.filter(actif=True).first()
    if not (mandat and BoardMembership.objects.filter(mandat=mandat).exists()):
        mandat = Mandat.objects.filter(boardmembership__isnull=False).order_by("-date_debut", "-pk").distinct().first()
    if mandat:
        for user in User.objects.filter(membership__boardmembership__mandat=mandat, is_active=True).distinct():
            accorder(user, "BUREAU")


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0009_accesgestion"),
        ("cms", "0019_newsletter_par_statut"),
    ]
    operations = [migrations.RunPython(creer_acces, migrations.RunPython.noop)]
