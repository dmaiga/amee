"""Liens vidéo acceptés pour les galeries.

Seuls les fournisseurs listés ici sont intégrés (iframe): jamais une adresse libre,
pour ne pas afficher n'importe quelle page dans le site.
"""
import re
from urllib.parse import parse_qs, urlparse

YOUTUBE_HOTES = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"}
VIMEO_HOTES = {"vimeo.com", "www.vimeo.com", "player.vimeo.com"}
DRIVE_HOTES = {"drive.google.com"}

FOURNISSEURS_ACCEPTES = "YouTube, Vimeo ou Google Drive"
_ID_YT = re.compile(r"^[A-Za-z0-9_-]{11}$")
_ID_DRIVE = re.compile(r"^[A-Za-z0-9_-]{10,}$")
_ID_VIMEO = re.compile(r"^\d{5,}$")
_HASH_VIMEO = re.compile(r"^[0-9a-f]{6,}$")


def analyser(lien):
    """Renvoie {'fournisseur', 'identifiant', 'embed', 'miniature', 'lien'} ou lève ValueError."""
    adresse = urlparse((lien or "").strip())
    if adresse.scheme not in ("http", "https") or not adresse.hostname:
        raise ValueError("Adresse invalide : collez le lien complet de la vidéo (https://…).")
    hote = adresse.hostname.lower()
    chemin = [p for p in adresse.path.split("/") if p]
    requete = parse_qs(adresse.query)

    if hote == "youtu.be" and chemin:
        return _youtube(chemin[0])
    if hote in YOUTUBE_HOTES:
        if chemin[:1] == ["watch"] and requete.get("v"):
            return _youtube(requete["v"][0])
        if len(chemin) >= 2 and chemin[0] in ("shorts", "embed", "live", "v"):
            return _youtube(chemin[1])
    if hote in VIMEO_HOTES:
        if hote == "player.vimeo.com" and len(chemin) >= 2 and chemin[0] == "video":
            return _vimeo(chemin[1], requete.get("h", [""])[0])
        if chemin and _ID_VIMEO.match(chemin[0]):
            return _vimeo(chemin[0], chemin[1] if len(chemin) > 1 and _HASH_VIMEO.match(chemin[1]) else "")
    if hote in DRIVE_HOTES:
        if len(chemin) >= 3 and chemin[0] == "file" and chemin[1] == "d":
            return _drive(chemin[2])
        if chemin[:1] == ["open"] and requete.get("id"):
            return _drive(requete["id"][0])
    raise ValueError(f"Lien non reconnu. Fournisseurs acceptés : {FOURNISSEURS_ACCEPTES}.")


def _youtube(identifiant):
    if not _ID_YT.match(identifiant):
        raise ValueError("Lien YouTube non reconnu.")
    return {
        "fournisseur": "youtube", "identifiant": identifiant,
        "embed": f"https://www.youtube-nocookie.com/embed/{identifiant}",
        "miniature": f"https://i.ytimg.com/vi/{identifiant}/hqdefault.jpg",
        "lien": f"https://www.youtube.com/watch?v={identifiant}",
    }


def _vimeo(identifiant, cle=""):
    if not _ID_VIMEO.match(identifiant):
        raise ValueError("Lien Vimeo non reconnu.")
    suffixe = f"?h={cle}" if cle else ""
    return {
        "fournisseur": "vimeo", "identifiant": identifiant,
        "embed": f"https://player.vimeo.com/video/{identifiant}{suffixe}",
        "miniature": "", "lien": f"https://vimeo.com/{identifiant}" + (f"/{cle}" if cle else ""),
    }


def _drive(identifiant):
    if not _ID_DRIVE.match(identifiant):
        raise ValueError("Lien Google Drive non reconnu.")
    return {
        "fournisseur": "drive", "identifiant": identifiant,
        "embed": f"https://drive.google.com/file/d/{identifiant}/preview",
        "miniature": "", "lien": f"https://drive.google.com/file/d/{identifiant}/view",
    }
