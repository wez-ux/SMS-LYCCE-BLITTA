

"""
Suivi des installations de PIRO SCOLARIS.

Chaque installation, mise à jour et démarrage du serveur :
  1. est noté dans un journal local : <dossier des données>/journal.txt
     (visible aussi dans l'application : menu Configuration) ;
  2. est signalé, si internet est disponible, au tableau de suivi central
     (app web « piro-scolaris-suivi ») de l'auteur de l'application.

Informations envoyées : établissement, ville, nom de l'ordinateur, compte
utilisateur, système, version de l'application, type d'événement, résultat.
AUCUNE donnée d'élève, de note ou de mot de passe n'est envoyée.

L'envoi ne bloque jamais l'application : sans internet, il est simplement ignoré.
"""
import getpass
import json
import os
import platform
import socket
import subprocess
import threading
import urllib.request
import uuid
from datetime import datetime

from django.conf import settings

# Adresse du tableau de bord de suivi (app « piro-scolaris-suivi » sur Vercel). Peut être remplacée par la
# variable d'environnement SMS_TELEMETRIE_URL (fichier .env).
TELEMETRIE_URL_DEFAUT = "https://piro-scolaris-suivi.vercel.app/api/evenements"
TELEMETRIE_CLE_DEFAUT = "piro-scolaris"


def _url():
    url = os.environ.get('SMS_TELEMETRIE_URL', '').strip()
    if url.lower() in ('0', 'non', 'off'):
        return None  # suivi désactivé volontairement
    if not url or 'REMPLACER_PAR_VOTRE_ID' in url or 'script.google.com' in url:
        url = TELEMETRIE_URL_DEFAUT  # valeur absente ou ancienne valeur provisoire
    if 'REMPLACER_PAR_VOTRE_ID' in url:
        return None
    return url


def _dossier_donnees():
    return str(getattr(settings, 'DATA_DIR', settings.BASE_DIR))


def chemin_journal():
    return os.path.join(_dossier_donnees(), 'journal.txt')


def identifiant_installation():
    """Identifiant unique et stable de cette installation (créé au premier appel)."""
    chemin = os.path.join(_dossier_donnees(), 'installation_id.txt')
    try:
        with open(chemin, encoding='utf-8') as f:
            ident = f.read().strip()
            if ident:
                return ident
    except OSError:
        pass
    ident = uuid.uuid4().hex[:12]
    try:
        with open(chemin, 'w', encoding='utf-8') as f:
            f.write(ident)
    except OSError:
        pass
    return ident


def _version_depuis_dossier_git():
    """Lit le commit courant directement dans .git (si git n'est pas dans le PATH)."""
    racine = os.path.join(str(settings.BASE_DIR), '.git')
    try:
        with open(os.path.join(racine, 'HEAD'), encoding='utf-8') as f:
            head = f.read().strip()
        if head.startswith('ref:'):
            ref = head.split(' ', 1)[1].strip()
            chemin = os.path.join(racine, *ref.split('/'))
            if os.path.exists(chemin):
                with open(chemin, encoding='utf-8') as f:
                    return f.read().strip()[:7]
            with open(os.path.join(racine, 'packed-refs'), encoding='utf-8') as f:
                for ligne in f:
                    if ligne.strip().endswith(ref):
                        return ligne.split()[0][:7]
        return head[:7]
    except OSError:
        return None


def version_application():
    try:
        sortie = subprocess.run(
            ['git', '-C', str(settings.BASE_DIR), 'log', '-1', '--format=%h %cs'],
            capture_output=True, text=True, timeout=5,
        )
        if sortie.returncode == 0 and sortie.stdout.strip():
            return sortie.stdout.strip()
    except Exception:
        pass
    return _version_depuis_dossier_git() or 'inconnue'


def _identite_etablissement():
    try:
        from .models import Etablissement
        etab = Etablissement.objects.order_by('id').first()
        if etab:
            return etab.nom_etablissement, etab.ville
    except Exception:
        pass
    return '', ''


def statistiques():
    """
    Chiffres globaux d'utilisation (aucune donnée personnelle) :
    élèves, professeurs, classes, notes, année scolaire, dernière connexion...
    """
    stats = {}
    try:
        from datetime import timedelta
        from django.utils import timezone
        from django.db.models import Max
        from .models import (Students, Professeurs, Classes, Matieres, Note, SessionYearModel,
                             CustomUser, Bulletin, ExamenBlanc)
        annee = SessionYearModel.get_current_session()
        eleves = Students.objects.all()
        if annee is not None:
            stats['annee_scolaire'] = str(getattr(annee, 'nom', '') or annee)
            eleves_annee = eleves.filter(annee_scolaire=annee)
            if eleves_annee.exists():
                eleves = eleves_annee
        stats['eleves'] = eleves.count()
        stats['professeurs'] = Professeurs.objects.count()
        stats['classes'] = Classes.objects.count()
        stats['matieres'] = Matieres.objects.count()
        stats['notes'] = Note.objects.count()
        stats['bulletins'] = Bulletin.objects.count()
        stats['examens_blancs'] = ExamenBlanc.objects.count()
        stats['comptes'] = CustomUser.objects.count()
        derniere = CustomUser.objects.aggregate(d=Max('last_login'))['d']
        stats['derniere_connexion'] = derniere.isoformat(timespec='minutes') if derniere else None
        stats['utilisateurs_actifs_7j'] = CustomUser.objects.filter(
            last_login__gte=timezone.now() - timedelta(days=7)).count()
    except Exception as e:
        stats['erreur'] = str(e)[:200]
    return stats


def construire_evenement(evenement, resultat='ok', message=''):
    nom, ville = _identite_etablissement()
    try:
        utilisateur = getpass.getuser()
    except Exception:
        utilisateur = os.environ.get('USERNAME') or os.environ.get('USER') or ''
    return {
        'cle': os.environ.get('SMS_TELEMETRIE_CLE', TELEMETRIE_CLE_DEFAUT),
        'horodatage': datetime.now().isoformat(timespec='seconds'),
        'evenement': evenement,
        'resultat': resultat,
        'message': (message or '')[:500],
        'etablissement': nom,
        'ville': ville,
        'ordinateur': socket.gethostname(),
        'utilisateur': utilisateur,
        'systeme': f"{platform.system()} {platform.release()}",
        'version': version_application(),
        'installation_id': identifiant_installation(),
        'dossier': str(settings.BASE_DIR),
        'stats': statistiques(),
    }


def ecrire_journal(donnees):
    ligne = (f"{donnees['horodatage']} | {donnees['evenement']:<12} | {donnees['resultat']:<6} | "
             f"{donnees['ordinateur']} ({donnees['utilisateur']}) | version {donnees['version']}")
    if donnees.get('message'):
        ligne += f" | {donnees['message']}"
    try:
        with open(chemin_journal(), 'a', encoding='utf-8') as f:
            f.write(ligne + '\n')
    except OSError:
        pass


def envoyer(donnees, timeout=8):
    """Envoie l'événement au récepteur central. Retourne True si reçu."""
    url = _url()
    if not url:
        return False
    try:
        corps = json.dumps(donnees).encode('utf-8')
        requete = urllib.request.Request(url, data=corps, headers={'Content-Type': 'application/json', 'User-Agent': 'PIRO-SCOLARIS/1.0'})
        with urllib.request.urlopen(requete, timeout=timeout) as reponse:
            return 200 <= reponse.status < 400
    except Exception:
        return False


def _fichier_version():
    return os.path.join(_dossier_donnees(), 'derniere_version.txt')


def _lire_version_memorisee():
    try:
        with open(_fichier_version(), encoding='utf-8') as f:
            return f.read().strip() or None
    except OSError:
        return None


def _memoriser_version(version):
    try:
        with open(_fichier_version(), 'w', encoding='utf-8') as f:
            f.write(version)
    except OSError:
        pass


def signaler(evenement, resultat='ok', message='', attendre=True):
    """Journal local + envoi central (en arrière-plan si attendre=False)."""
    donnees = construire_evenement(evenement, resultat, message)
    ecrire_journal(donnees)
    if evenement in ('installation', 'mise_a_jour') and resultat == 'ok':
        _memoriser_version(donnees['version'])
    if attendre:
        return envoyer(donnees)
    threading.Thread(target=envoyer, args=(donnees,), daemon=True).start()
    return None


def _signal_quotidien():
    """Envoie au plus un signal « demarrage » par jour (avec les statistiques)."""
    if os.path.exists(os.path.join(_dossier_donnees(), 'mode_archive.json')):
        return  # consultation d'une archive : les chiffres ne seraient pas ceux de l'année en cours
    marque = os.path.join(_dossier_donnees(), '.dernier_signal')
    aujourd_hui = datetime.now().strftime('%Y-%m-%d')
    try:
        with open(marque, encoding='utf-8') as f:
            if f.read().strip() == aujourd_hui:
                return
    except OSError:
        pass
    if signaler('demarrage', attendre=True):
        try:
            with open(marque, 'w', encoding='utf-8') as f:
                f.write(aujourd_hui)
        except OSError:
            pass


def _detecter_mise_a_jour():
    """
    Compare la version actuelle à la dernière version connue. Une mise à jour faite
    par n'importe quel moyen (mettre-a-jour.bat ancien, git pull à la main...) est
    ainsi signalée au premier démarrage qui suit.
    """
    actuelle = version_application()
    if actuelle == 'inconnue':
        return
    connue = _lire_version_memorisee()
    if connue is None:
        _memoriser_version(actuelle)  # première exécution : version de référence
        return
    if connue.split()[0] != actuelle.split()[0]:
        signaler('mise_a_jour', 'ok', f"{connue} -> {actuelle} (détectée au démarrage)", attendre=True)


def signaler_demarrage():
    """
    Au démarrage du serveur : signale une éventuelle mise à jour, puis un signal
    par jour (vérifié toutes les heures tant que le serveur tourne).
    """
    def _boucle():
        import time
        try:
            _detecter_mise_a_jour()
        except Exception:
            pass
        while True:
            try:
                _signal_quotidien()
            except Exception:
                pass
            time.sleep(3600)

    threading.Thread(target=_boucle, daemon=True).start()


def lire_journal(nb_lignes=50):
    try:
        with open(chemin_journal(), encoding='utf-8') as f:
            lignes = f.readlines()
        return [l.rstrip('\n') for l in lignes[-nb_lignes:]][::-1]
    except OSError:
        return []
