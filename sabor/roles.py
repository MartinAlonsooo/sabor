# sabor/roles.py
from functools import wraps
from django.shortcuts import redirect
from django.core.exceptions import PermissionDenied
from django.urls import reverse

def get_user_role(user):
    """
    Retorna el rol principal del usuario según los perfiles asociados.
    Posibles valores: 'cliente', 'proveedor', 'repartidor', 'administrador', None.
    """
    if not user.is_authenticated:
        return None

    # Orden de prioridad (ajústalo si quieres otro criterio)
    if getattr(user, 'is_superuser', False) or getattr(user, 'is_staff', False):
        return 'administrador'
    if hasattr(user, 'cliente_perfil'):
        return 'cliente'
    if hasattr(user, 'proveedor_perfil'):
        return 'proveedor'
    if hasattr(user, 'repartidor_perfil'):
        return 'repartidor'
    
    # Si no tiene ningún perfil asociado
    return None


def role_required(*allowed_roles, redirect_to=None, raise_403=False):
    """
    Decorador para restringir vistas a ciertos roles.
    
    Ejemplos:
        @role_required('cliente')
        @role_required('proveedor', 'administrador')
    
    Parámetros:
        *allowed_roles: lista de roles permitidos.
        redirect_to: nombre de URL a la que redirigir si no tiene permiso.
                     Si es None y raise_403=True, lanza PermissionDenied.
        raise_403: si True, lanza un 403 en vez de redirigir.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user

            if not user.is_authenticated:
                # Podrías cambiarlo a tu login principal si quieres
                return redirect('clientes:login_cliente')

            role = get_user_role(user)

            if role not in allowed_roles:
                if raise_403:
                    raise PermissionDenied("No tienes permiso para acceder a esta vista.")
                # Redirección por defecto si no se especifica otra
                if redirect_to:
                    return redirect(redirect_to)
                # Redirigimos a un dashboard genérico o al home
                return redirect('clientes:home_cliente')

            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def redirect_user_by_role(user):
    """
    Devuelve la URL adecuada según el rol del usuario.
    Úsalo después del login.
    """
    role = get_user_role(user)

    if role == 'cliente':
        return reverse('clientes:dashboard_cliente')
    if role == 'proveedor':
        return reverse('proveedores:dashboard_proveedor')
    if role == 'repartidor':
        # Asegúrate de tener esta URL creada (la veremos más abajo)
        return reverse('repartidores:panel_repartidor')
    if role == 'administrador':
        # Panel del restaurante/admin
        return reverse('restaurante:dashboard')

    # Si no se reconoce el rol, lo mandas al home
    return reverse('clientes:home_cliente')
