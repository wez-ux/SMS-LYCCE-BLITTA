from django.db.utils import DatabaseError


def etablissement(request):
    """Rend l'établissement configuré disponible dans tous les templates : {{ etablissement.nom_etablissement }}."""
    from .models import Etablissement
    try:
        etab = Etablissement.get_solo()
    except DatabaseError:
        # Base pas encore migrée (première installation)
        etab = None
    return {'etablissement': etab, 'ETABLISSEMENT': etab}


def alertes_admin(request):
    """Sur le tableau de bord de l'administrateur : comptes partageant le même email."""
    user = getattr(request, 'user', None)
    if not (user and user.is_authenticated and str(getattr(user, 'user_type', '')) == '1'):
        return {}
    if request.path.rstrip('/') != '/admin_home':
        return {}
    try:
        from .comptes import doublons, decrire
        return {'doublons_emails': [(e, [decrire(c) for c in comptes]) for e, comptes in doublons()]}
    except DatabaseError:
        return {}


def mode_archive(request):
    """Bandeau « consultation d'archive » dans toutes les pages."""
    return {'mode_archive': getattr(request, 'mode_archive', None)}
