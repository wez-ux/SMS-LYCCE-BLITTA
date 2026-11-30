"""
Configure l'identité de l'établissement depuis la ligne de commande
(utilisé par le script d'installation). Tout reste modifiable ensuite
depuis l'interface : menu « Configuration ».

Exemple :
    python manage.py configurer_etablissement --nom "LYCÉE DE SOTOUBOUA" \
        --ville SOTOUBOUA --logo /chemin/vers/logo.png
"""
import os

from django.core.files import File
from django.core.management.base import BaseCommand, CommandError

from student_management_app.models import Etablissement


class Command(BaseCommand):
    help = "Configure le nom, la ville, le logo... de l'établissement"

    CHAMPS = {
        'nom': 'nom_etablissement',
        'ville': 'ville',
        'inspection': 'inspection',
        'direction': 'direction_regionale',
        'ministere': 'ministere',
        'email': 'email',
        'telephone': 'telephone',
        'filigrane': 'texte_filigrane',
        'couleur': 'couleur_principale',
    }

    def add_arguments(self, parser):
        for option in self.CHAMPS:
            parser.add_argument(f'--{option}')
        parser.add_argument('--logo', help="Chemin d'une image (PNG/JPG) à utiliser comme logo")
        parser.add_argument('--afficher', action='store_true', help="Affiche la configuration actuelle")

    def handle(self, *args, **options):
        etab = Etablissement.get_solo()

        modifie = False
        for option, champ in self.CHAMPS.items():
            valeur = options.get(option)
            if valeur is not None and valeur.strip() != '':
                setattr(etab, champ, valeur.strip())
                modifie = True

        logo = options.get('logo')
        if logo:
            logo = os.path.expanduser(logo.strip().strip('"').strip("'"))
            if not os.path.isfile(logo):
                raise CommandError(f"Logo introuvable : {logo}")
            with open(logo, 'rb') as f:
                etab.logo.save(os.path.basename(logo), File(f), save=False)
            modifie = True

        if modifie:
            etab.save()
            self.stdout.write(self.style.SUCCESS("Établissement configuré."))

        self.stdout.write(f"  Nom      : {etab.nom_etablissement}")
        self.stdout.write(f"  Ville    : {etab.ville or '-'}")
        self.stdout.write(f"  Logo     : {etab.logo.name if etab.a_un_logo else '(logo par défaut)'}")
