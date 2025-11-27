# sabor/roles.py
from functools import wraps
from django.shortcuts import redirect
from django.http import HttpResponseForbidden

def get_user_role(user):
    """
    Devuelve el rol principal del usuario según los modelos de perfil
    que ya tienes definidos.
    """
    if not user.is_authenticated:
        return None

    # Ajusta estos nombres al related_name de tus modelos
    if hasattr(user, "cliente_perfil"):
        return "cliente"
    if hasattr(user, "proveedor_perfil"):
        return "proveedor"
    if hasattr(user, "repartidor_perfil"):
        return "repartidor"
    if user.is_staff:
        return "admin"

    return None


def role_required(*allowed_roles):
    """
    Decorador para restringir vistas a ciertos roles.
    Uso:
        @login_required
        @role_required("proveedor")
        def panel_oferta_proveedor(...):

        @login_required
        @role_required("admin", "proveedor")
        def vista_mixta(...):
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("clientes:login_cliente")

            role = get_user_role(request.user)

            if role not in allowed_roles:
                # Puedes redirigir a otra página en vez de 403
                return HttpResponseForbidden("No tienes permisos para acceder a esta sección.")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator
