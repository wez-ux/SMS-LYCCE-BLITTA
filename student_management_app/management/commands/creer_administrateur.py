"""
Crée (ou met à jour) le compte administrateur principal.
Utilisé par le script d'installation.

    python manage.py creer_administrateur --email admin@lycee.tg --password "MotDePasse"
"""
from django.core.management.base import BaseCommand, CommandError

from student_management_app.models import CustomUser


class Command(BaseCommand):
    help = "Crée le compte administrateur (connexion par email)"

    def add_arguments(self, parser):
        parser.add_argument('--email', required=True)
        parser.add_argument('--password', required=True)
        parser.add_argument('--nom', default='Administrateur')
        parser.add_argument('--prenom', default='')
        parser.add_argument('--seulement-si-aucun', action='store_true',
                            help="Ne rien faire si un administrateur existe déjà")

    def handle(self, *args, **options):
        if options['seulement_si_aucun'] and CustomUser.objects.filter(user_type="1").exists():
            self.stdout.write("Un administrateur existe déjà : rien à faire.")
            return
        email = options['email'].strip().lower()
        password = options['password']
        if '@' not in email:
            raise CommandError("Adresse email invalide")
        if len(password) < 6:
            raise CommandError("Le mot de passe doit contenir au moins 6 caractères")

        user = CustomUser.objects.filter(email__iexact=email).first()
        if user is None:
            username = email.split('@')[0]
            base, i = username, 1
            while CustomUser.objects.filter(username=username).exists():
                i += 1
                username = f"{base}{i}"
            user = CustomUser(username=username, email=email, user_type="1")
            cree = True
        else:
            cree = False

        user.first_name = options['prenom'] or user.first_name
        user.last_name = options['nom'] or user.last_name
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()

        if cree:
            self.stdout.write(self.style.SUCCESS(f"Administrateur créé : {email}"))
        else:
            self.stdout.write(self.style.SUCCESS(f"Mot de passe de {email} mis à jour"))
