"""
Sauvegarde complète : base de données + fichiers (photos, logos...) dans un zip.

    python manage.py sauvegarder                      -> ./sauvegardes/
    python manage.py sauvegarder --dest D:/Sauvegardes --garder 30

La base est copiée avec l'API de sauvegarde SQLite : on peut sauvegarder
pendant que le serveur tourne.
"""
import os
import sqlite3
import tempfile
import zipfile
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Sauvegarde la base de données et les fichiers téléversés dans un zip"

    def add_arguments(self, parser):
        parser.add_argument('--dest', default=os.path.join(os.getcwd(), 'sauvegardes'))
        parser.add_argument('--garder', type=int, default=20,
                            help="Nombre de sauvegardes à conserver (les plus anciennes sont supprimées)")

    def handle(self, *args, **options):
        dest = os.path.abspath(options['dest'])
        os.makedirs(dest, exist_ok=True)
        horodatage = datetime.now().strftime('%Y-%m-%d_%Hh%M%S')
        zip_path = os.path.join(dest, f'sauvegarde_{horodatage}.zip')

        db_path = str(settings.DATABASES['default']['NAME'])
        media_root = str(settings.MEDIA_ROOT)

        with tempfile.TemporaryDirectory() as tmp:
            copie_db = os.path.join(tmp, 'db.sqlite3')
            if os.path.exists(db_path):
                source = sqlite3.connect(db_path)
                cible = sqlite3.connect(copie_db)
                with cible:
                    source.backup(cible)
                cible.close()
                source.close()

            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                if os.path.exists(copie_db):
                    zf.write(copie_db, 'db.sqlite3')
                if os.path.isdir(media_root):
                    for racine, _dirs, fichiers in os.walk(media_root):
                        for nom in fichiers:
                            chemin = os.path.join(racine, nom)
                            zf.write(chemin, os.path.join('media', os.path.relpath(chemin, media_root)))

        self.stdout.write(self.style.SUCCESS(f"Sauvegarde créée : {zip_path}"))

        garder = options['garder']
        if garder and garder > 0:
            anciennes = sorted(f for f in os.listdir(dest) if f.startswith('sauvegarde_') and f.endswith('.zip'))
            for ancienne in anciennes[:-garder]:
                try:
                    os.remove(os.path.join(dest, ancienne))
                except OSError:
                    pass
