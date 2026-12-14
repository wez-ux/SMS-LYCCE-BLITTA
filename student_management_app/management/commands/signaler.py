"""
Note un événement dans le journal local et le signale au suivi central.
Utilisé par l'installateur et par mettre-a-jour.bat / .sh.

    python manage.py signaler --evenement mise_a_jour --resultat ok
"""
from django.core.management.base import BaseCommand

from student_management_app.telemetrie import signaler


class Command(BaseCommand):
    help = "Signale une installation / mise à jour (journal local + suivi central)"

    def add_arguments(self, parser):
        parser.add_argument('--evenement', default='installation')
        parser.add_argument('--resultat', default='ok')
        parser.add_argument('--message', default='')

    def handle(self, *args, **options):
        recu = signaler(options['evenement'], options['resultat'], options['message'], attendre=True)
        self.stdout.write("Événement noté" + (" et transmis." if recu else " (transmission impossible ou désactivée)."))
