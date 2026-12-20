"""
Archives des années scolaires clôturées.

À la clôture d'une année :
  1. une copie complète de la base est enregistrée dans
     <dossier des données>/archives_annees/  (jamais supprimée automatiquement) ;
  2. la copie est vérifiée (on y retrouve bien toutes les notes de l'année) ;
  3. seulement ensuite, les notes de l'année et les résultats calculés à partir
     d'elles (moyennes, rangs, statistiques, bulletins) sont supprimés.

Pour réimprimer un ancien bulletin : menu « Historique & restauration »,
rubrique « Archives des années », bouton « Consulter ». L'application bascule
temporairement sur la base archivée (lecture seule : toute saisie est bloquée),
puis « Revenir à l'année en cours » remet la base actuelle, sans rien perdre.
"""
import json
import os
import re
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import datetime

from django.conf import settings
from django.db import connections, transaction

from . import restauration


# ---------------------------------------------------------------------------
# Emplacements
# ---------------------------------------------------------------------------
def _dossier_donnees():
    return str(getattr(settings, 'DATA_DIR', settings.BASE_DIR))


def dossier_archives():
    chemin = os.path.join(_dossier_donnees(), 'archives_annees')
    os.makedirs(chemin, exist_ok=True)
    return chemin


def fichier_mode():
    return os.path.join(_dossier_donnees(), 'mode_archive.json')


def _slug(texte):
    return re.sub(r'[^A-Za-z0-9-]+', '-', str(texte)).strip('-') or 'annee'


def _identifiant_valide(ident):
    return bool(re.fullmatch(r'[A-Za-z0-9-]+__\d{8}-\d{6}', ident or ''))


# ---------------------------------------------------------------------------
# Données d'une année
# ---------------------------------------------------------------------------
def _querysets_a_purger(annee):
    """Notes de l'année et résultats calculés à partir d'elles."""
    from .models import (Note, ExamenNote, MoyenneExamen, Moyenne, MoyenneCategorie, RangMatiere,
                         StatsClasseTrimestre, Bulletin, MoyenneAnnuelle)
    return [
        ('notes', Note.objects.filter(trimestre__annee_scolaire=annee)),
        ("notes d'examens blancs", ExamenNote.objects.filter(examen__annee_scolaire=annee)),
        ("moyennes d'examens blancs", MoyenneExamen.objects.filter(examen__annee_scolaire=annee)),
        ('moyennes', Moyenne.objects.filter(periode__annee_scolaire=annee)),
        ('moyennes par catégorie', MoyenneCategorie.objects.filter(periode__annee_scolaire=annee)),
        ('rangs par matière', RangMatiere.objects.filter(periode__annee_scolaire=annee)),
        ('statistiques de classe', StatsClasseTrimestre.objects.filter(trimestre__annee_scolaire=annee)),
        ('bulletins', Bulletin.objects.filter(annee_scolaire=annee)),
        ('moyennes annuelles', MoyenneAnnuelle.objects.filter(annee_scolaire=annee)),
    ]


def compter(annee):
    return {nom: qs.count() for nom, qs in _querysets_a_purger(annee)}


def _ids_periodes(annee):
    from .models import Periode
    return list(Periode.objects.filter(annee_scolaire=annee).values_list('id', flat=True))


# ---------------------------------------------------------------------------
# Création / vérification / purge
# ---------------------------------------------------------------------------
def creer_archive(annee, utilisateur='système'):
    """Copie la base dans archives_annees/ et vérifie la copie. Retourne les métadonnées."""
    ident = f"{_slug(annee.nom)}__{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    dossier = dossier_archives()
    chemin = os.path.join(dossier, ident + '.sqlite3')
    restauration._copier_base(restauration.chemin_base(), chemin)

    # Vérification : la copie contient bien toutes les notes de l'année
    comptes = compter(annee)
    ids = _ids_periodes(annee)
    con = sqlite3.connect(f"file:{chemin}?mode=ro", uri=True)
    try:
        if con.execute("PRAGMA integrity_check").fetchone()[0] != 'ok':
            raise RuntimeError("La copie d'archive est endommagée")
        if ids:
            marques = ','.join('?' * len(ids))
            nb = con.execute(
                f"SELECT COUNT(*) FROM student_management_app_note WHERE trimestre_id IN ({marques})", ids
            ).fetchone()[0]
        else:
            nb = 0
    finally:
        con.close()
    if nb != comptes['notes']:
        os.remove(chemin)
        raise RuntimeError(f"Archive incomplète ({nb} notes au lieu de {comptes['notes']}) : rien n'a été supprimé")

    meta = {
        'id': ident,
        'annee': annee.nom,
        'date': datetime.now().isoformat(timespec='seconds'),
        'utilisateur': utilisateur,
        'comptes': comptes,
        'taille': os.path.getsize(chemin),
        'origine': 'clôture',
    }
    with open(os.path.join(dossier, ident + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


def purger_notes(annee):
    """Supprime les notes de l'année et les résultats calculés. Retourne le détail."""
    detail = {}
    with transaction.atomic():
        for nom, qs in _querysets_a_purger(annee):
            detail[nom] = qs.count()
            qs.delete()
    return detail


def archiver_et_purger(annee, utilisateur='système'):
    meta = creer_archive(annee, utilisateur)
    detail = purger_notes(annee)
    nb_notes_examens = detail.get("notes d'examens blancs", 0)
    restauration.noter(
        'cloture_annee',
        f"Année {annee.nom} clôturée : archive « {meta['id']} » créée, "
        f"{detail.get('notes', 0)} notes et {nb_notes_examens} notes d'examens supprimées",
        utilisateur,
    )
    return meta, detail


# ---------------------------------------------------------------------------
# Liste / import
# ---------------------------------------------------------------------------
def lister_archives():
    archives = []
    dossier = dossier_archives()
    for nom in sorted(os.listdir(dossier), reverse=True):
        if not nom.endswith('.json'):
            continue
        try:
            with open(os.path.join(dossier, nom), encoding='utf-8') as f:
                meta = json.load(f)
        except (OSError, ValueError):
            continue
        if not os.path.exists(os.path.join(dossier, meta.get('id', '') + '.sqlite3')):
            continue
        meta['date_affichage'] = datetime.fromisoformat(meta['date']).strftime('%d/%m/%Y à %H:%M')
        meta['taille_mo'] = round(meta.get('taille', 0) / 1024 / 1024, 1)
        meta['nb_notes'] = (meta.get('comptes') or {}).get('notes')
        archives.append(meta)
    return archives


def chemin_archive(ident):
    if not _identifiant_valide(ident):
        raise ValueError("Archive invalide")
    chemin = os.path.join(dossier_archives(), ident + '.sqlite3')
    if not os.path.exists(chemin):
        raise FileNotFoundError("Archive introuvable")
    return chemin


def importer_archive(fichier, libelle='', utilisateur='système'):
    """
    Ajoute une base venant d'ailleurs (clé USB, sauvegarde .zip de PIRO SCOLARIS
    ou fichier db.sqlite3) à la liste des archives consultables.
    """
    with tempfile.TemporaryDirectory() as tmp:
        brut = os.path.join(tmp, 'televerse')
        with open(brut, 'wb') as f:
            for morceau in fichier.chunks():
                f.write(morceau)
        base = brut
        if zipfile.is_zipfile(brut):
            with zipfile.ZipFile(brut) as zf:
                noms = [n for n in zf.namelist() if n.endswith('.sqlite3')]
                if not noms:
                    raise ValueError("Le fichier .zip ne contient pas de base de données (db.sqlite3)")
                base = os.path.join(tmp, 'db.sqlite3')
                with zf.open(noms[0]) as src, open(base, 'wb') as dst:
                    shutil.copyfileobj(src, dst)
        try:
            con = sqlite3.connect(f"file:{base}?mode=ro", uri=True)
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if 'student_management_app_note' not in tables:
                raise ValueError("Ce fichier n'est pas une base PIRO SCOLARIS")
            nb_notes = con.execute("SELECT COUNT(*) FROM student_management_app_note").fetchone()[0]
            annees = [r[0] for r in con.execute("SELECT nom FROM student_management_app_sessionyearmodel ORDER BY id")]
            con.close()
        except sqlite3.DatabaseError:
            raise ValueError("Fichier illisible : ce n'est pas une base de données SQLite")

        libelle = (libelle or '').strip() or (', '.join(annees) if annees else 'Base importée')
        ident = f"{_slug(libelle)[:40]}__{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        shutil.copyfile(base, os.path.join(dossier_archives(), ident + '.sqlite3'))
    meta = {
        'id': ident, 'annee': libelle, 'date': datetime.now().isoformat(timespec='seconds'),
        'utilisateur': utilisateur, 'comptes': {'notes': nb_notes},
        'taille': os.path.getsize(os.path.join(dossier_archives(), ident + '.sqlite3')),
        'origine': 'import',
    }
    with open(os.path.join(dossier_archives(), ident + '.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    restauration.noter('import_archive', f"Archive importée : {libelle} ({nb_notes} notes)", utilisateur)
    return meta


# ---------------------------------------------------------------------------
# Consultation (bascule temporaire sur une archive)
# ---------------------------------------------------------------------------
def mode_archive():
    """Informations sur l'archive en cours de consultation, ou None."""
    try:
        with open(fichier_mode(), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _remplacer_base(source):
    for conn in connections.all():
        conn.close()
    with restauration._verrou:
        restauration._copier_base(source, restauration.chemin_base())
    from django.core.management import call_command
    call_command('migrate', interactive=False, verbosity=0)


def ouvrir_archive(ident, utilisateur='système'):
    if mode_archive():
        raise RuntimeError("Une archive est déjà ouverte : revenez d'abord à l'année en cours")
    source = chemin_archive(ident)
    meta = next((a for a in lister_archives() if a['id'] == ident), {'annee': ident})
    # 1. l'état actuel est mis de côté (et reste aussi visible comme point de restauration)
    point = restauration.creer_point('avant_consultation_archive',
                                     f"Base de l'année en cours, avant consultation de l'archive {meta['annee']}",
                                     utilisateur)
    # 2. on note le mode AVANT de remplacer la base (en cas de coupure, on sait revenir)
    with open(fichier_mode(), 'w', encoding='utf-8') as f:
        json.dump({'archive': ident, 'annee': meta['annee'], 'point_retour': point,
                   'depuis': datetime.now().isoformat(timespec='seconds'), 'par': utilisateur}, f,
                  ensure_ascii=False)
    try:
        _remplacer_base(source)
    except Exception:
        os.remove(fichier_mode())
        raise
    restauration.noter('consultation_archive', f"Ouverture de l'archive {meta['annee']} (lecture seule)",
                       utilisateur, point=point)


def fermer_archive(utilisateur='système'):
    mode = mode_archive()
    if not mode:
        return
    retour = os.path.join(restauration.dossier_points(), mode['point_retour'] + '.sqlite3')
    if not os.path.exists(retour):
        raise FileNotFoundError("La sauvegarde de l'année en cours est introuvable : contactez le support "
                                f"(point {mode['point_retour']})")
    _remplacer_base(retour)
    os.remove(fichier_mode())
    restauration.noter('fin_consultation_archive', f"Retour à l'année en cours (fin de consultation de {mode['annee']})",
                       utilisateur)
