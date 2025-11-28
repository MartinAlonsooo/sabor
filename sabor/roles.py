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


def redirect_user_by_role(user):
    """
    Redirige al usuario a su dashboard correspondiente según su rol.
    Retorna el nombre de la URL con namespace para usar con redirect().
    """
    if not user.is_authenticated:
        return 'clientes:login_cliente'
    
    rol = get_user_role(user)
    
    if rol == 'administrador':
        return 'restaurante:dashboard_admin'
    elif rol == 'proveedor':
        return 'proveedores:dashboard_proveedor'  # Si tienes esta vista
    elif rol == 'repartidor':
        return 'repartidores:dashboard_repartidor'  # Si tienes esta vista
    elif rol == 'cliente':
        return 'clientes:dashboard_cliente'
    else:
        # Usuario sin perfil → redirigir a completar perfil o página principal
        return 'clientes:completar_perfil'


def role_required(*roles):
    """
    Decorador para requerir que el usuario tenga uno de los roles especificados.
    
    Uso:
        @role_required('administrador', 'cliente')
        def mi_vista(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('clientes:login_cliente')
            
            user_role = get_user_role(request.user)
            
            if user_role not in roles:
                raise PermissionDenied("No tienes permiso para acceder a esta página.")
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def staff_required(view_func):
    """
    Decorador simple para requerir que el usuario sea staff.
    
    Uso:
        @staff_required
        def mi_vista_admin(request):
            ...
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('clientes:login_cliente')
        
        if not request.user.is_staff:
            raise PermissionDenied("Debes ser administrador para acceder a esta página.")
        
        return view_func(request, *args, **kwargs)
    return wrapper