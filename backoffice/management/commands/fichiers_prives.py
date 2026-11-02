"""Met en conformité les fichiers déjà enregistrés (import de la production).

- déplace les fichiers à données personnelles de media/ vers le stockage privé;
- recompresse les images existantes (réduction, retrait des métadonnées).

Rien n'est supprimé: un fichier déplacé disparaît de media/, un fichier recompressé
garde son nom. Lancer d'abord avec --dry-run.
"""
import os
import shutil
from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.files.base import ContentFile

from amee import uploads
from amee.fields import SecureImageField
from amee.private_files import REGISTRY


class Command(BaseCommand):
    help = "Déplace les fichiers privés hors de media/ et recompresse les images existantes."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Affiche ce qui serait fait.")
        parser.add_argument("--skip-move", action="store_true", help="Ne déplace pas les fichiers privés.")
        parser.add_argument("--skip-images", action="store_true", help="Ne recompresse pas les images.")

    def handle(self, *args, dry_run=False, skip_move=False, skip_images=False, **options):
        if not skip_move:
            self.move_private(dry_run)
        if not skip_images:
            self.compress_images(dry_run)

    def move_private(self, dry_run):
        media = Path(settings.MEDIA_ROOT)
        private = Path(settings.PRIVATE_MEDIA_ROOT)
        moved = 0
        for prefix in REGISTRY:
            source = media / prefix
            if not source.is_dir():
                continue
            for file in sorted(p for p in source.rglob("*") if p.is_file()):
                target = private / file.relative_to(media)
                self.stdout.write(f"déplace {file.relative_to(media)}")
                moved += 1
                if dry_run:
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    self.stderr.write(f"  existe déjà dans le stockage privé, ignoré: {target}")
                    continue
                shutil.move(str(file), str(target))
        self.stdout.write(self.style.SUCCESS(f"{moved} fichier(s) privé(s) {'à déplacer' if dry_run else 'déplacé(s)'}."))

    def compress_images(self, dry_run):
        done = saved = 0
        for model in apps.get_models():
            for field in model._meta.get_fields():
                if not isinstance(field, SecureImageField):
                    continue
                for obj in model.objects.exclude(**{field.name: ""}).exclude(**{f"{field.name}__isnull": True}):
                    fieldfile = getattr(obj, field.name)
                    try:
                        with fieldfile.storage.open(fieldfile.name, "rb") as handle:
                            original = handle.read()
                        before = len(original)
                        kind = uploads.detect_kind(ContentFile(original))
                        if kind not in uploads.IMAGE_KINDS:
                            continue
                        content, _ = uploads.optimize_image(
                            ContentFile(original), kind, max_side=field.max_side, convert_png=False
                        )
                    except (OSError, ValueError) as exc:
                        self.stderr.write(f"{model.__name__} #{obj.pk} {field.name}: {exc}")
                        continue
                    after = len(content)
                    if after >= before:
                        continue
                    done += 1
                    saved += before - after
                    self.stdout.write(f"{model.__name__} #{obj.pk} {field.name}: {before // 1024} Ko -> {after // 1024} Ko")
                    if not dry_run:
                        path = fieldfile.storage.path(fieldfile.name)
                        with open(path, "wb") as out:
                            out.write(content.read())
        self.stdout.write(self.style.SUCCESS(
            f"{done} image(s) {'à recompresser' if dry_run else 'recompressée(s)'}, {saved // 1024} Ko gagnés."
        ))
