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
