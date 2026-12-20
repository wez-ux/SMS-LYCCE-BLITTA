"""
Points de restauration et journal des actions sensibles.

- Avant chaque suppression (classe, élève, matière, année scolaire, note...)
  et avant chaque promotion, une copie complète de la base est enregistrée :
  un « point de restauration ».
- Depuis le menu « Historique & restauration », l'administrateur peut remettre
  la base dans l'état d'un point de restauration. L'état actuel est lui-même
  sauvegardé juste avant : une restauration peut donc toujours être annulée.
- Chaque action est notée dans un journal (qui, quoi, quand), conservé hors de
  la base pour qu'une restauration ne l'efface pas.

Fichiers (dans le dossier des données, à côté de db.sqlite3) :
    points_restauration/<horodatage>.sqlite3   copie de la base
    points_restauration/<horodatage>.json      description du point
    journal_actions.jsonl                      journal des actions
"""
import json
import os
import re
import sqlite3
import threading
from datetime import datetime, timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.db import connections

NB_POINTS_MAX = 80   # au-delà, les plus anciens sont supprimés (sauf ceux de moins de 7 jours)

_verrou = threading.Lock()


# ---------------------------------------------------------------------------
# Emplacements
# ---------------------------------------------------------------------------
def _dossier_donnees():
    return str(getattr(settings, 'DATA_DIR', settings.BASE_DIR))


def dossier_points():
    chemin = os.path.join(_dossier_donnees(), 'points_restauration')
    os.makedirs(chemin, exist_ok=True)
    return chemin


def chemin_base():
    return str(settings.DATABASES['default']['NAME'])


def chemin_journal():
    return os.path.join(_dossier_donnees(), 'journal_actions.jsonl')


def _identifiant_valide(ident):
    return bool(re.fullmatch(r'\d{8}-\d{6}-\d{6}', ident or ''))


def _nom_utilisateur(user):
    if user is None or not getattr(user, 'is_authenticated', False):
        return 'système'
    nom = f"{user.first_name} {user.last_name}".strip()
    return f"{nom} <{user.email}>" if nom else (user.email or user.username)


LIBELLES = {
    'suppression_classe': 'Suppression de classe',
    'suppression_eleve': "Suppression d'élève",
    'suppression_professeur': 'Suppression de professeur',
    'suppression_secretaire': 'Suppression de secrétaire',
    'suppression_econome': "Suppression d'économe",
    'suppression_matiere': 'Suppression de matière',
    'suppression_categorie': 'Suppression de catégorie',
    'suppression_note': 'Suppression de note',
    'suppression_note_examen': "Suppression de note d'examen",
    'suppression_examen': "Suppression d'examen blanc",
    'suppression_annee_scolaire': "Suppression d'année scolaire",
    'suppression_periode': 'Suppression de période',
    'promotion': 'Promotion',
    'annulation_promotion': 'Annulation de promotion',
    'restauration': 'Restauration',
    'point_manuel': 'Point de restauration manuel',
    'avant_restauration': 'Avant restauration',
    'manuel': 'Manuel',
    'cloture_annee': "Clôture d'année (archive + suppression des notes)",
    'import_archive': "Import d'une archive",
    'consultation_archive': "Consultation d'une archive",
    'fin_consultation_archive': "Fin de consultation d'archive",
    'avant_consultation_archive': "Avant consultation d'archive",
}


# ---------------------------------------------------------------------------
# Journal
# ---------------------------------------------------------------------------
def noter(action, description='', utilisateur='système', point=None, resultat='ok'):
    entree = {
        'date': datetime.now().isoformat(timespec='seconds'),
        'utilisateur': utilisateur,
        'action': action,
        'description': description,
        'point': point,
        'resultat': resultat,
    }
    try:
        with open(chemin_journal(), 'a', encoding='utf-8') as f:
            f.write(json.dumps(entree, ensure_ascii=False) + '\n')
    except OSError:
        pass
    return entree


def lire_journal(limite=200):
    try:
        with open(chemin_journal(), encoding='utf-8') as f:
            lignes = f.readlines()
    except OSError:
        return []
    entrees = []
    for ligne in reversed(lignes[-limite:]):
        try:
            entree = json.loads(ligne)
        except ValueError:
            continue
        entree['libelle'] = LIBELLES.get(entree.get('action'), entree.get('action'))
        entrees.append(entree)
    return entrees


# ---------------------------------------------------------------------------
# Points de restauration
# ---------------------------------------------------------------------------
def _copier_base(source, destination):
    """Copie cohérente d'une base SQLite (fonctionne pendant que le serveur tourne)."""
    src = sqlite3.connect(source, timeout=30)
    dst = sqlite3.connect(destination, timeout=30)
    try:
        with dst:
            src.backup(dst)
    finally:
        dst.close()
        src.close()


def creer_point(action, description='', utilisateur='système'):
    """Enregistre une copie de la base et retourne l'identifiant du point."""
    base = chemin_base()
    if not os.path.exists(base):
        return None
    with _verrou:
        ident = datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        dossier = dossier_points()
        _copier_base(base, os.path.join(dossier, ident + '.sqlite3'))
        meta = {
            'id': ident,
            'date': datetime.now().isoformat(timespec='seconds'),
            'action': action,
            'description': description,
            'utilisateur': utilisateur,
            'taille': os.path.getsize(os.path.join(dossier, ident + '.sqlite3')),
        }
        with open(os.path.join(dossier, ident + '.json'), 'w', encoding='utf-8') as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
        _nettoyer()
    return ident


def lister_points():
    points = []
    dossier = dossier_points()
    for nom in sorted(os.listdir(dossier), reverse=True):
        if not nom.endswith('.json'):
            continue
        try:
            with open(os.path.join(dossier, nom), encoding='utf-8') as f:
                meta = json.load(f)
        except (OSError, ValueError):
            continue
        if os.path.exists(os.path.join(dossier, meta.get('id', '') + '.sqlite3')):
            meta['date_affichage'] = datetime.fromisoformat(meta['date']).strftime('%d/%m/%Y à %H:%M:%S')
            meta['taille_mo'] = round(meta.get('taille', 0) / 1024 / 1024, 1)
            points.append(meta)
    return points


def _nettoyer():
    """Garde les NB_POINTS_MAX points les plus récents (et tous ceux de moins de 7 jours)."""
    points = sorted(
        (n[:-5] for n in os.listdir(dossier_points()) if n.endswith('.json')),
        reverse=True,
    )
    limite_recente = (datetime.now() - timedelta(days=7)).strftime('%Y%m%d')
    # Le point qui permet de quitter une archive en consultation ne doit jamais être supprimé
    proteges = set()
    try:
        with open(os.path.join(_dossier_donnees(), 'mode_archive.json'), encoding='utf-8') as f:
            proteges.add(json.load(f).get('point_retour'))
    except (OSError, ValueError):
        pass
    for ident in points[NB_POINTS_MAX:]:
        if ident[:8] >= limite_recente or ident in proteges:
            continue
        for ext in ('.sqlite3', '.json'):
            try:
                os.remove(os.path.join(dossier_points(), ident + ext))
            except OSError:
                pass


def restaurer_point(ident, utilisateur='système'):
    """
    Remet la base dans l'état du point `ident`.
    L'état actuel est d'abord enregistré comme nouveau point (restauration annulable).
    Retourne l'identifiant du point de sécurité.
    """
    if not _identifiant_valide(ident):
        raise ValueError("Point de restauration invalide")
    source = os.path.join(dossier_points(), ident + '.sqlite3')
    if not os.path.exists(source):
        raise FileNotFoundError("Point de restauration introuvable")

    meta_point = next((p for p in lister_points() if p['id'] == ident), {})
    securite = creer_point(
        'avant_restauration',
        f"État juste avant la restauration du point du {meta_point.get('date_affichage', ident)}",
        utilisateur,
    )

    # Ferme les connexions Django puis réécrit la base depuis le point
    for conn in connections.all():
        conn.close()
    with _verrou:
        _copier_base(source, chemin_base())

    # Une copie faite avant une mise à jour de l'application peut avoir un
    # schéma plus ancien : on applique les migrations manquantes.
    from django.core.management import call_command
    call_command('migrate', interactive=False, verbosity=0)

    noter('restauration', f"Base restaurée au point du {meta_point.get('date_affichage', ident)} "
                          f"({meta_point.get('description', '')})", utilisateur, point=securite)
    return securite


# ---------------------------------------------------------------------------
# Décorateur pour les vues qui suppriment / modifient en masse
# ---------------------------------------------------------------------------
def action_protegee(action, decrire=None, methodes=('GET', 'POST')):
    """
    Avant d'exécuter la vue : crée un point de restauration et note l'action.
    `decrire(request, **kwargs)` retourne une description lisible de l'objet visé
    (ou lève une exception pour bloquer l'action avec un message d'erreur).
    """
    def deco(vue):
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if request.method not in methodes:
                return vue(request, *args, **kwargs)
            utilisateur = _nom_utilisateur(getattr(request, 'user', None))
            description = ''
            if decrire is not None:
                try:
                    description = decrire(request, **kwargs) or ''
                except ActionRefusee as refus:
                    messages.error(request, str(refus))
                    noter(action, str(refus), utilisateur, resultat='refusé')
                    return refus.reponse(request)
                except Exception:
                    description = ''
            try:
                point = creer_point(action, description, utilisateur)
            except Exception as e:  # ne jamais bloquer l'application pour une sauvegarde
                point = None
                noter(action, f"{description} (point de restauration impossible : {e})", utilisateur,
                      resultat='alerte')
            reponse = vue(request, *args, **kwargs)
            noter(action, description, utilisateur, point=point)
            return reponse
        return enveloppe
    return deco


class ActionRefusee(Exception):
    """Levée par une fonction `decrire` pour bloquer une action dangereuse."""

    def __init__(self, message, redirection='admin_home'):
        super().__init__(message)
        self.redirection = redirection

    def reponse(self, request):
        from django.shortcuts import redirect
        return redirect(self.redirection)
