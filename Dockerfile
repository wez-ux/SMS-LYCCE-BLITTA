# Image Python
FROM python:3.11

# Variables d’environnement
# ENV PYTHONDONTWRITEBYTECODE 1
# ENV PYTHONUNBUFFERED 1

# Dossier de travail
WORKDIR /app

# Installer dépendances système
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copier les dépendances Python
COPY requirements.txt /app/
RUN pip install --upgrade pip
RUN pip install -r requirements.txt

# Copier le projet
COPY . /app/

# Collect static
RUN python manage.py collectstatic --noinput

# Port exposé
EXPOSE 8000

# Commande de lancement
CMD ["gunicorn", "student_management_system.wsgi:application", "--bind", "0.0.0.0:8000"]
