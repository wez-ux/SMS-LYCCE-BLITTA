"""
Descriptions (et blocages) des actions sensibles, utilisées par
restauration.action_protegee dans HodViews.py.

Chaque fonction retourne une description lisible de ce qui va être supprimé,
ou lève ActionRefusee pour empêcher une suppression dangereuse.
"""
from .models import (Classes, CustomUser, Economes, ExamenBlanc, ExamenNote, Matieres,
                     Note, Periode, Professeurs, Secretaire, SessionYearModel, Students,
                     CategorieMatiere)
from .restauration import ActionRefusee


def _nom(user):
    return f"{user.first_name} {user.last_name}".strip() or user.email


def classe(request, classe_id=None, **_):
    c = Classes.objects.filter(pk=classe_id).first()
    if c is None:
        return f"Classe n°{classe_id} (introuvable)"
    nb = Students.objects.filter(classe_id=c).count()
    if nb:
        raise ActionRefusee(
            f"Suppression refusée : la classe « {c.classe_name} » contient encore {nb} élève(s). "
            f"Déplacez ou supprimez d'abord ses élèves, puis supprimez la classe.",
            redirection='manage_classe',
        )
    nb_matieres = Matieres.objects.filter(classe_id=c).count()
    return f"Classe « {c.classe_name} » (vide, {nb_matieres} matière(s))"


def eleve(request, student_id=None, **_):
    e = Students.objects.select_related('admin', 'classe_id').filter(pk=student_id).first()
    if e is None:
        return f"Élève n°{student_id} (introuvable)"
    nb_notes = Note.objects.filter(eleve=e).count()
    return f"Élève {_nom(e.admin)} – classe {e.classe_id.classe_name if e.classe_id else '?'} ({nb_notes} note(s))"


def professeur(request, professeur_id=None, **_):
    p = Professeurs.objects.select_related('admin').filter(pk=professeur_id).first()
    return f"Professeur {_nom(p.admin)}" if p else f"Professeur n°{professeur_id}"


def secretaire(request, secretaire_id=None, **_):
    s = Secretaire.objects.select_related('admin').filter(pk=secretaire_id).first()
    return f"Secrétaire {_nom(s.admin)}" if s else f"Secrétaire n°{secretaire_id}"


def econome(request, econome_id=None, **_):
    e = Economes.objects.select_related('admin').filter(pk=econome_id).first()
    return f"Économe {_nom(e.admin)}" if e else f"Économe n°{econome_id}"


def matiere(request, matiere_id=None, **_):
    m = Matieres.objects.select_related('classe_id').filter(pk=matiere_id).first()
    if m is None:
        return f"Matière n°{matiere_id}"
    nb_notes = Note.objects.filter(matiere=m).count()
    return f"Matière « {m.matiere_name} » – classe {m.classe_id.classe_name if m.classe_id else '?'} ({nb_notes} note(s))"


def categorie(request, categorie_id=None, **_):
    c = CategorieMatiere.objects.filter(pk=categorie_id).first()
    return f"Catégorie de matières « {c.nom} »" if c else f"Catégorie n°{categorie_id}"


def note(request, note_id=None, **_):
    n = Note.objects.select_related('eleve__admin', 'matiere', 'trimestre').filter(pk=note_id).first()
    if n is None:
        return f"Note n°{note_id}"
    return f"Note de {_nom(n.eleve.admin)} en {n.matiere.matiere_name} ({n.trimestre.periode_name})"


def note_examen(request, note_id=None, **_):
    n = ExamenNote.objects.select_related('examen', 'matiere').filter(pk=note_id).first()
    if n is None:
        return f"Note d'examen n°{note_id}"
    return f"Note d'examen blanc « {n.examen.nom} » en {n.matiere.matiere_name}"


def examen(request, examen_id=None, **_):
    e = ExamenBlanc.objects.filter(pk=examen_id).first()
    return f"Examen blanc « {e.nom} »" if e else f"Examen n°{examen_id}"


def annee_scolaire(request, annee_id=None, **_):
    a = SessionYearModel.objects.filter(pk=annee_id).first()
    if a is None:
        return f"Année scolaire n°{annee_id}"
    nb = Students.objects.filter(annee_scolaire=a).count()
    if nb:
        raise ActionRefusee(
            f"Suppression refusée : l'année scolaire « {a.nom} » contient {nb} élève(s). "
            f"La supprimer effacerait aussi ces élèves, leurs notes et leurs bulletins.",
            redirection='manage_anneescolaire',
        )
    return f"Année scolaire « {a.nom} » (sans élèves)"


def periode(request, periode_id=None, **_):
    p = Periode.objects.select_related('annee_scolaire').filter(pk=periode_id).first()
    if p is None:
        return f"Période n°{periode_id}"
    nb_notes = Note.objects.filter(trimestre=p).count()
    if nb_notes:
        raise ActionRefusee(
            f"Suppression refusée : la période « {p.periode_name} » contient {nb_notes} note(s). "
            f"La supprimer effacerait toutes ces notes et les moyennes associées.",
            redirection='manage_periode',
        )
    return f"Période « {p.periode_name} » ({p.annee_scolaire.nom if p.annee_scolaire else ''}, sans notes)"


def promotion(request, **_):
    return "Exécution des promotions de fin d'année"


def annulation_promotion(request, **_):
    return "Annulation de la dernière promotion"
