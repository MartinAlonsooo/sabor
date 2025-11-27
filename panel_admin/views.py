from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from proveedores.models import ProveedorRegistro
from proveedores.utils import transferir_a_proveedor

# 👇 Importa el decorador de roles centralizado
from sabor.roles import role_required


@login_required
@role_required("admin")
def dashboard(request):
    """
    Panel principal del administrador.
    Muestra conteo de solicitudes de proveedores pendientes y aprobadas.
    Rol requerido: admin (user.is_staff o equivalente según get_user_role).
    """
    pendientes = ProveedorRegistro.objects.filter(aprobado=False).count()
    aprobadas = ProveedorRegistro.objects.filter(aprobado=True).count()

    context = {
        "pendientes": pendientes,
        "aprobadas": aprobadas,
    }
    return render(request, "panel_admin/dashboard.html", context)


@login_required
@role_required("admin")
def lista_solicitudes_proveedor(request):
    """
    Lista de solicitudes de registro de proveedores, separadas en:
    - pendientes de aprobación
    - ya aprobadas
    Rol requerido: admin.
    """
    pendientes = ProveedorRegistro.objects.filter(aprobado=False)
    aprobadas = ProveedorRegistro.objects.filter(aprobado=True)

    context = {
        "pendientes": pendientes,
        "aprobadas": aprobadas,
    }
    return render(request, "panel_admin/solicitudes_proveedor.html", context)


@login_required
@role_required("admin")
def aprobar_solicitud_proveedor(request, registro_id):
    """
    Permite al administrador aprobar una solicitud de proveedor.
    Al confirmar (POST), transfiere los datos a Proveedor y marca la solicitud como aprobada.
    Rol requerido: admin.
    """
    registro = get_object_or_404(ProveedorRegistro, id=registro_id, aprobado=False)

    if request.method == "POST":
        # transferir_a_proveedor debe encargarse de crear el Proveedor
        transferir_a_proveedor(registro)
        messages.success(
            request,
            f"Proveedor '{registro.nombre_empresa}' ha sido aprobado y creado."
        )
        return redirect("panel_admin:lista_solicitudes_proveedor")

    context = {
        "registro": registro,
    }
    return render(request, "panel_admin/confirmar_aprobacion.html", context)
