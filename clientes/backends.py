from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.models import User

class EmailBackend(ModelBackend):
    """
    Backend de autenticación que permite usar email en lugar de username
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        try:
            # Buscar usuario por email
            user = User.objects.get(email=username)
        except User.DoesNotExist:
            return None
        except User.MultipleObjectsReturned:
            # Si hay múltiples usuarios con el mismo email, tomar el primero
            user = User.objects.filter(email=username).first()
        
        # Verificar la contraseña
        if user and user.check_password(password):
            return user
        return None
    
    def get_user(self, user_id):
        try:
            return User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return None