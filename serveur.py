"""
Lance PIRO SCOLARIS en serveur local (Windows, macOS, Linux).

    python serveur.py              -> http://localhost:8000
    python serveur.py --port 8080

Le serveur écoute sur tout le réseau local : les autres ordinateurs de
l'établissement peuvent s'y connecter avec http://<IP-de-ce-PC>:8000
"""
import argparse
import os
import socket
import sys
import webbrowser
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "student_management_system.settings")
os.makedirs(os.path.join(BASE_DIR, "staticfiles"), exist_ok=True)  # évite un avertissement WhiteNoise


def ip_locale():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def main():
    parser = argparse.ArgumentParser(description="Serveur local PIRO SCOLARIS")
    parser.add_argument("--host", default=os.environ.get("SMS_HOST", "0.0.0.0"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("SMS_PORT", "8000")))
    parser.add_argument("--no-browser", action="store_true", help="Ne pas ouvrir le navigateur")
    args = parser.parse_args()

    from django.core.wsgi import get_wsgi_application
    application = get_wsgi_application()

    # Suivi des installations : journal local + signal au plus une fois par jour
    try:
        from student_management_app.telemetrie import signaler_demarrage
        signaler_demarrage()
    except Exception:
        pass

    from waitress import serve

    url_locale = f"http://localhost:{args.port}"
    print("=" * 60)
    print(" PIRO SCOLARIS - serveur démarré")
    print(f"   Sur cet ordinateur     : {url_locale}")
    print(f"   Depuis le réseau local : http://{ip_locale()}:{args.port}")
    print(" Laissez cette fenêtre ouverte. Fermez-la pour arrêter le serveur.")
    print("=" * 60)

    if not args.no_browser:
        threading.Timer(2.0, lambda: webbrowser.open(url_locale)).start()

    serve(application, host=args.host, port=args.port, threads=8)


if __name__ == "__main__":
    main()
