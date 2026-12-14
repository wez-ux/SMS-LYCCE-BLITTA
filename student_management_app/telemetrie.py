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
    return 'inconnue'


def _identite_etablissement():
    try:
        from .models import Etablissement
        etab = Etablissement.objects.order_by('id').first()
        if etab:
            return etab.nom_etablissement, etab.ville
    except Exception:
        pass
    return '', ''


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


def signaler(evenement, resultat='ok', message='', attendre=True):
    """Journal local + envoi central (en arrière-plan si attendre=False)."""
    donnees = construire_evenement(evenement, resultat, message)
    ecrire_journal(donnees)
    if attendre:
        return envoyer(donnees)
    threading.Thread(target=envoyer, args=(donnees,), daemon=True).start()
    return None


def signaler_demarrage():
    """Au démarrage du serveur : au plus un signal par jour."""
    marque = os.path.join(_dossier_donnees(), '.dernier_signal')
    aujourd_hui = datetime.now().strftime('%Y-%m-%d')
    try:
        with open(marque, encoding='utf-8') as f:
            if f.read().strip() == aujourd_hui:
                return
    except OSError:
        pass

    def _travail():
        if signaler('demarrage', attendre=True):
            try:
                with open(marque, 'w', encoding='utf-8') as f:
                    f.write(aujourd_hui)
            except OSError:
                pass

    threading.Thread(target=_travail, daemon=True).start()


def lire_journal(nb_lignes=50):
    try:
        with open(chemin_journal(), encoding='utf-8') as f:
            lignes = f.readlines()
        return [l.rstrip('\n') for l in lignes[-nb_lignes:]][::-1]
    except OSError:
        return []
