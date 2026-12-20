"""
Pendant la consultation d'une archive (année clôturée), l'application est en
lecture seule : on peut naviguer et imprimer, mais aucune saisie n'est acceptée
(elle serait perdue au retour à l'année en cours).
"""
from django.contrib import messages
from django.shortcuts import redirect

from .archives_annees import mode_archive

AUTORISES_POST = ('/doLogin', '/historique/archives/fermer/')


class ModeArchiveMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        mode = mode_archive()
        request.mode_archive = mode
        if mode:
            chemin = request.path
            bloque = False
            if request.method not in ('GET', 'HEAD', 'OPTIONS'):
                bloque = not (chemin in AUTORISES_POST or 'pdf' in chemin.lower())
            elif '/delete' in chemin:
                bloque = True
            if bloque:
                messages.error(request, f"Consultation de l'archive « {mode.get('annee')} » : lecture seule. "
                                        "Revenez à l'année en cours pour modifier des données.")
                return redirect(request.META.get('HTTP_REFERER') or '/historique/')
        return self.get_response(request)
