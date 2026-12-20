"""
Liste les comptes qui partagent la même adresse email (ce qui gênait la connexion).

    python manage.py verifier_emails
Pour corriger, donnez un autre email à l'un des comptes (Modifier dans l'application),
ou : python manage.py shell -c "from student_management_app.models import CustomUser as U; U.objects.filter(id=ID).update(email='nouvel@email')"
"""
from django.core.management.base import BaseCommand

from student_management_app.comptes import doublons, decrire


class Command(BaseCommand):
    help = "Liste les adresses email utilisées par plusieurs comptes"

    def handle(self, *args, **options):
        liste = doublons()
        if not liste:
            self.stdout.write(self.style.SUCCESS("Aucun doublon : chaque compte a sa propre adresse email."))
            return
        for email, comptes in liste:
            self.stdout.write(self.style.WARNING(email))
            for c in comptes:
                self.stdout.write(f"   n°{c.id:<5} {decrire(c)}  (identifiant : {c.username})")
