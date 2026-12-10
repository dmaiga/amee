from django.core.management.base import BaseCommand

from cms import video_traitement


class Command(BaseCommand):
    help = "Convertit les vidéos téléversées en attente (MP4 720p léger) puis supprime les originaux."

    def add_arguments(self, parser):
        parser.add_argument("--limite", type=int, default=3, help="Nombre maximal de vidéos traitées par passage (3 par défaut).")

    def handle(self, *args, limite, **options):
        if not video_traitement.ffmpeg_bin():
            self.stderr.write("ffmpeg est introuvable : installez-le ou renseignez FFMPEG_BIN.")
            return
        reussies, echouees = video_traitement.traiter_en_attente(limite=limite)
        self.stdout.write(f"Vidéos converties : {reussies} ; en échec : {echouees}.")
