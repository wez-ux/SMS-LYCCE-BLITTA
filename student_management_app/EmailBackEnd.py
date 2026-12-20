from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class EmailBackEnd(ModelBackend):
    """
    Connexion par adresse email.
    Si plusieurs comptes partagent la même adresse (anciennes données), le mot de
    passe est vérifié sur chacun d'eux au lieu de provoquer une erreur.

    Remarque : views.doLogin appelle EmailBackEnd.authenticate(request, ...)
    directement sur la classe, donc `self` vaut la requête : ne pas l'utiliser.
    """
    def authenticate(self, username=None, password=None, **kwargs):
        UserModel = get_user_model()
        email = (username or '').strip()
        if not email or password is None:
            return None
        for user in UserModel.objects.filter(email__iexact=email).order_by('id'):
            if user.check_password(password) and getattr(user, 'is_active', True):
                return user
        # Même durée de calcul qu'avec un compte existant (limite la détection des emails)
        UserModel().set_password(password)
        return None
