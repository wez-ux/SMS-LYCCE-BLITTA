from django.apps import AppConfig


class StudentManagementAppConfig(AppConfig):
    name = 'student_management_app'

    def ready(self):
        # Vérification de l'unicité des emails des comptes
        from . import comptes  # noqa: F401
