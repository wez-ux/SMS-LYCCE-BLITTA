"""
Unicité des adresses email des comptes.

La connexion se fait par email : deux comptes avec le même email rendaient la
connexion impossible (erreur 500 « MultipleObjectsReturned »).

- Un compte ne peut plus être créé, ni modifié, avec un email déjà utilisé
  par un autre compte (comparaison sans tenir compte des majuscules).
- Les doublons déjà présents dans une base ne bloquent rien : un compte
  existant peut toujours être enregistré tant que son email ne change pas
  (connexion, modification du nom, etc.).
"""
from django.db.models import Count
from django.db.models.functions import Lower
from django.db.models.signals import pre_save
from django.dispatch import receiver


class EmailDejaUtilise(ValueError):
    pass


def normaliser(email):
    return (email or '').strip()


def compte_avec_email(email, exclure_id=None):
    """Retourne un autre compte qui utilise déjà cet email (ou None)."""
    from .models import CustomUser
    email = normaliser(email)
    if not email:
        return None
    qs = CustomUser.objects.filter(email__iexact=email)
    if exclure_id:
        qs = qs.exclude(pk=exclure_id)
    return qs.first()


def doublons():
    """Liste des emails utilisés par plusieurs comptes : [(email, [comptes...]), ...]."""
    from .models import CustomUser
    emails = (CustomUser.objects.exclude(email='')
              .annotate(e=Lower('email')).values('e')
              .annotate(n=Count('id')).filter(n__gt=1).values_list('e', flat=True))
    resultat = []
    for e in emails:
        comptes = list(CustomUser.objects.filter(email__iexact=e).order_by('id'))
        resultat.append((e, comptes))
    return resultat


TYPES = {'1': 'Administrateur', '2': 'Professeur', '3': 'Élève', '4': 'Économe', '5': 'Secrétaire',
         '6': 'Surveillant', '7': 'Bibliothèque', '8': 'Cantine', '9': 'Médecine'}


def decrire(user):
    nom = f"{user.first_name} {user.last_name}".strip() or user.username
    return f"{nom} ({TYPES.get(str(user.user_type), 'compte')})"


@receiver(pre_save, sender='student_management_app.CustomUser')
def verifier_email_unique(sender, instance, update_fields=None, **kwargs):
    if update_fields is not None and 'email' not in update_fields:
        return  # ex. mise à jour de last_login à la connexion
    instance.email = normaliser(instance.email)
    if not instance.email:
        return
    if instance.pk:
        ancien = sender.objects.filter(pk=instance.pk).values_list('email', flat=True).first()
        if ancien is not None and ancien.lower() == instance.email.lower():
            return  # email inchangé : on ne bloque pas un doublon déjà existant
    autre = compte_avec_email(instance.email, exclure_id=instance.pk)
    if autre is not None:
        raise EmailDejaUtilise(
            f"L'adresse email « {instance.email} » est déjà utilisée par {decrire(autre)}. "
            f"Chaque compte doit avoir sa propre adresse email (elle sert à se connecter)."
        )
