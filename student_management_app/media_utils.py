import os

from django.conf import settings


def chemin_media(nom_ou_url):
    """
    Convertit un nom de fichier média (« profile_pics/x.jpg ») ou une URL
    (« /media/x.jpg ») en chemin disque dans MEDIA_ROOT.
    Retourne None si le fichier n'existe pas.
    """
    if not nom_ou_url:
        return None
    nom = str(nom_ou_url)
    if nom.startswith(settings.MEDIA_URL):
        nom = nom[len(settings.MEDIA_URL):]
    nom = nom.lstrip('/\\')
    chemin = os.path.join(settings.MEDIA_ROOT, nom)
    return chemin if os.path.exists(chemin) else None
