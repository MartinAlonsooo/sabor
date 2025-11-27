from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.hashers import check_password
from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string
from django.views.decorators.http import require_http_methods
from django.db import transaction
import logging

from sabor.roles import role_required  # sistema de roles

from .models import Proveedor, TipoProveedor, ProveedorRegistro
from restaurante.models import Plato
from .forms import ProveedorForm, OfertaPlatoFormset, ProveedorRegistroForm

logger = logging.getLogger(__name__)


# ============================================================
# 1. GESTIÓN ADMINISTRATIVA (ROL: admin)
# ============================================================

@login_required
@role_required('admin')
def lista_proveedores(request):
    proveedores = Proveedor.objects.all().order_by('nombre_empresa')
    busqueda = request.GET.get('busqueda')

    if busqueda:
        proveedores = proveedores.filter(
            Q(nombre_empresa__icontains=busqueda) |
            Q(rut_empresa__icontains=busqueda) |
            Q(email_contacto__icontains=busqueda)
        )

    return render(request, 'proveedores/lista_proveedores.html', {
        'proveedores': proveedores,
        'page_title': 'Proveedores registrados',
        'menu_activo': 'lista_proveedores',
    })


@login_required
@role_required('admin')
def crear_editar_proveedor(request, proveedor_id=None):

    if proveedor_id:
        proveedor = get_object_or_404(Proveedor, id=proveedor_id)
        es_edicion = True
    else:
        proveedor = None
        es_edicion = False

    if request.method == 'POST':
        form = ProveedorForm(request.POST, instance=proveedor)
        if form.is_valid():
            form.save()
            messages.success(request,
                "Proveedor actualizado correctamente." if es_edicion else
                "Proveedor creado exitosamente."
            )
            return redirect('proveedores:lista_proveedores')
        else:
            messages.error(request, "Error en el formulario.")
    else:
        form = ProveedorForm(instance=proveedor)

    return render(request, 'proveedores/crear_editar_proveedor.html', {
        'form': form,
        'es_edicion': es_edicion,
        'titulo': "Editar Proveedor" if es_edicion else "Registrar Nuevo Proveedor",
    })


@login_required
@role_required('admin')
def agregar_proveedor_view(request):
    return render(request, 'proveedores/agregar_proveedor.html')



# ============================================================
# 2. VISTAS DEL PROVEEDOR (ROL: proveedor)
# ============================================================

@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def proveedor_dashboard(request):

    try:
        proveedor = request.user.proveedor_perfil

        if not proveedor.activo:
            messages.error(request, "Tu perfil está inactivo.")
            logout(request)
            return redirect('proveedores:login_proveedor')

        return render(request, 'proveedores/dashboard.html', {
            'proveedor': proveedor,
            'nombre_empresa': proveedor.nombre_empresa,
            'page_title': 'Dashboard del Proveedor',
            'menu_activo': 'dashboard',
        })

    except Proveedor.DoesNotExist:
        messages.error(request, "No tienes perfil de proveedor.")
        logout(request)
        return redirect('proveedores:login_proveedor')


@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def panel_oferta_proveedor(request):

    proveedor = request.user.proveedor_perfil
    platos = Plato.objects.filter(proveedor=proveedor)
    OfertaFormset = OfertaPlatoFormset(request.POST or None, queryset=platos)

    if request.method == 'POST':
        if OfertaFormset.is_valid():
            OfertaFormset.save()
            messages.success(request, "Oferta actualizada.")
            return redirect('proveedores:panel_oferta_proveedor')
        else:
            messages.error(request, "Corrige los errores.")

    return render(request, 'proveedores/panel_oferta.html', {
        'proveedor': proveedor,
        'formset': OfertaFormset,
        'page_title': 'Gestión de oferta',
        'menu_activo': 'oferta',
    })


@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def editar_proveedor_view_simple(request, pk):

    proveedor = get_object_or_404(Proveedor, pk=pk, user=request.user)

    if request.method == 'POST':
        form = ProveedorForm(request.POST, instance=proveedor)
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil actualizado.')
            return redirect('proveedores:dashboard_proveedor')
        else:
            messages.error(request, 'Corrige los errores.')
    else:
        form = ProveedorForm(instance=proveedor)

    return render(request, 'proveedores/editar_proveedor.html', {
        'form': form,
        'proveedor': proveedor,
        'page_title': 'Editar perfil',
        'menu_activo': 'perfil',
    })



# ============================================================
# 3. LOGIN DEL PROVEEDOR
# ============================================================

@require_http_methods(["GET", "POST"])
def proveedor_login(request):

    template_name = 'proveedores/login.html'
    rut_empresa = ''
    email_contacto = ''

    if request.method == 'POST':
        rut_empresa = request.POST.get('rut_empresa', '').strip()
        password = request.POST.get('password', '').strip()

        if not rut_empresa or not password:
            messages.error(request, "El RUT y la contraseña son obligatorios.")
            return render(request, template_name)

        try:
            proveedor = Proveedor.objects.get(rut_empresa=rut_empresa)

            if proveedor.user is None:
                messages.error(request, "Proveedor sin usuario asignado.")
                raise Exception("usuario nulo")

            if check_password(password, proveedor.user.password):
                login(request, proveedor.user, backend='django.contrib.auth.backends.ModelBackend')
                return redirect('proveedores:dashboard_proveedor')
            else:
                messages.error(request, "Contraseña incorrecta.")

        except Proveedor.DoesNotExist:
            messages.error(request, "RUT no encontrado.")

        return render(request, template_name)

    return render(request, template_name)


@login_required(login_url='proveedores:login_proveedor')
def proveedor_logout(request):
    logout(request)
    messages.info(request, "Sesión cerrada.")
    return redirect('proveedores:login_proveedor')



# ============================================================
# 4. REGISTRO DE PROVEEDORES
# ============================================================

def registro_proveedor(request):

    template_name = 'proveedores/registro_solicitud.html'

    if request.method == 'POST':
        form = ProveedorRegistroForm(request.POST, request.FILES)

        if form.is_valid():
            with transaction.atomic():
                form.save()

            messages.success(request, "Solicitud enviada con éxito.")
            return redirect('proveedores:registro_proveedor')
        else:
            messages.error(request, "Corrige los errores.")

    else:
        form = ProveedorRegistroForm()

    return render(request, template_name, {
        'form': form,
        'tipos_proveedor': TipoProveedor.objects.all().order_by('nombre'),
    })
@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def ofertas_proveedor_view(request):
    """
    Vista para mostrar las ofertas activas que el proveedor tiene publicadas.
    """
    try:
        proveedor = request.user.proveedor_perfil
    except:
        messages.error(request, "No se encontró tu perfil de proveedor.")
        return redirect('proveedores:login_proveedor')

    platos = Plato.objects.filter(proveedor=proveedor, disponible=True)

    context = {
        'proveedor': proveedor,
        'platos': platos,
        'page_title': 'Mis ofertas',
        'menu_activo': 'ofertas',
    }
    return render(request, 'proveedores/ofertas_proveedor.html', context)
