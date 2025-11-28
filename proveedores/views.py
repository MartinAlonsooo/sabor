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

from sabor.roles import role_required  # ✅ sistema de roles

from .models import Proveedor, TipoProveedor, ProveedorRegistro
from restaurante.models import Plato
from .forms import ProveedorForm, OfertaPlatoFormset, ProveedorRegistroForm

logger = logging.getLogger(__name__)


# ----------------------------------------------------------------------
# 1. VISTAS DE GESTIÓN ADMINISTRATIVA (ROL: ADMINISTRADOR) - F.1
# ----------------------------------------------------------------------

@login_required
@role_required('administrador')
def lista_proveedores(request):
    """
    Lista todos los proveedores registrados en el sistema.
    Solo para administrador. Permite filtrar por nombre, RUT o email (F.1).
    """
    proveedores = Proveedor.objects.all().order_by('nombre_empresa')
    busqueda = request.GET.get('busqueda')

    if busqueda:
        proveedores = proveedores.filter(
            Q(nombre_empresa__icontains=busqueda) |
            Q(rut_empresa__icontains=busqueda) |
            Q(email_contacto__icontains=busqueda)
        )

    context = {
        'proveedores': proveedores,
        'page_title': 'Proveedores registrados',
        'menu_activo': 'lista_proveedores',
    }
    return render(request, 'proveedores/lista_proveedores.html', context)


@login_required
@role_required('administrador')
def crear_editar_proveedor(request, proveedor_id=None):
    """
    Admin crea un nuevo proveedor o edita uno existente (F.1).
    """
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
            mensaje = "Proveedor actualizado correctamente." if es_edicion else "Proveedor creado exitosamente."
            messages.success(request, mensaje)
            return redirect('proveedores:lista_proveedores')
        else:
            messages.error(request, "Error en el formulario. Por favor, revisa los datos.")
    else:
        form = ProveedorForm(instance=proveedor)

    context = {
        'form': form,
        'es_edicion': es_edicion,
        'titulo': "Editar Proveedor" if es_edicion else "Registrar Nuevo Proveedor",
    }
    return render(request, 'proveedores/crear_editar_proveedor.html', context)


@login_required
@role_required('administrador')
def agregar_proveedor_view(request):
    """
    Vista simple (placeholder) si quieres un flujo visual de 'Agregar proveedor'
    distinto al crear_editar_proveedor.
    """
    return render(request, 'proveedores/agregar_proveedor.html')


# ----------------------------------------------------------------------
# 2. VISTAS DEL PROVEEDOR (ROL: PROVEEDOR) - F.3
# ----------------------------------------------------------------------

@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def proveedor_dashboard(request):
    """
    Dashboard principal para el proveedor.
    Verifica que tenga un perfil activo.
    """
    try:
        proveedor = request.user.proveedor_perfil

        if not proveedor.activo:
            messages.error(request, "Tu perfil de proveedor está inactivo. Contacta a administración.")
            logout(request)
            return redirect('proveedores:login_proveedor')

        context = {
            'proveedor': proveedor,
            'nombre_empresa': proveedor.nombre_empresa,
            'page_title': 'Dashboard del Proveedor',
            'menu_activo': 'dashboard',
        }
        return render(request, 'proveedores/dashboard.html', context)

    except Proveedor.DoesNotExist:
        messages.error(request, "Acceso no autorizado. No tienes un perfil de proveedor registrado.")
        logout(request)
        return redirect('proveedores:login_proveedor')


@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def panel_oferta_proveedor(request):
    """
    Permite al proveedor gestionar la oferta de sus platos:
    precio, stock y disponibilidad (F.3).
    """
    try:
        proveedor = request.user.proveedor_perfil
    except Proveedor.DoesNotExist:
        messages.error(request, "No tienes un perfil de proveedor asociado.")
        return redirect('proveedores:login_proveedor')

    platos = Plato.objects.filter(proveedor=proveedor)
    OfertaFormset = OfertaPlatoFormset(request.POST or None, queryset=platos)

    if request.method == 'POST':
        if OfertaFormset.is_valid():
            OfertaFormset.save()
            messages.success(request, "La oferta y disponibilidad de platos ha sido actualizada.")
            return redirect('proveedores:panel_oferta_proveedor')
        else:
            messages.error(request, "Error al actualizar la oferta. Revisa los datos ingresados.")

    context = {
        'proveedor': proveedor,
        'formset': OfertaFormset,
        'page_title': 'Gestión de oferta',
        'menu_activo': 'oferta',
    }
    return render(request, 'proveedores/panel_oferta.html', context)


@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def editar_proveedor_view_simple(request, pk):
    """
    El proveedor edita su propio perfil.
    """
    proveedor = get_object_or_404(Proveedor, pk=pk, user=request.user)

    if request.method == 'POST':
        form = ProveedorForm(request.POST, instance=proveedor)
        if form.is_valid():
            form.save()
            messages.success(request, '¡Datos del proveedor actualizados exitosamente!')
            return redirect('proveedores:dashboard_proveedor')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = ProveedorForm(instance=proveedor)

    context = {
        'form': form,
        'proveedor': proveedor,
        'page_title': 'Editar perfil de proveedor',
        'menu_activo': 'perfil',
    }
    return render(request, 'proveedores/editar_proveedor.html', context)


@login_required(login_url='proveedores:login_proveedor')
@role_required('proveedor')
def ofertas_proveedor_view(request):
    """
    Vista para mostrar las ofertas actuales del proveedor (opcional).
    """
    proveedor = request.user.proveedor_perfil
    platos = Plato.objects.filter(proveedor=proveedor, disponible=True)

    context = {
        'proveedor': proveedor,
        'platos': platos,
        'page_title': 'Mis ofertas',
        'menu_activo': 'ofertas',
    }
    return render(request, 'proveedores/ofertas_proveedor.html', context)


# ----------------------------------------------------------------------
# 3. AUTENTICACIÓN DEL PROVEEDOR (LOGIN / LOGOUT)
# ----------------------------------------------------------------------

@require_http_methods(["GET", "POST"])
def proveedor_login(request):
    """
    Maneja la lógica de inicio de sesión para proveedores.
    Autentica por RUT de empresa + contraseña.
    """
    template_name = 'proveedores/login.html'
    rut_empresa = ''
    email_contacto = ''

    if request.method == 'POST':
        rut_empresa = request.POST.get('rut_empresa', '').strip()
        password = request.POST.get('password', '').strip()
        email_contacto = request.POST.get('email_contacto', '').strip().lower()

        if not rut_empresa or not password:
            messages.error(request, "El RUT y la contraseña son obligatorios.")
            return render(request, template_name, {
                'rut_empresa': rut_empresa,
                'email_contacto': email_contacto,
            })

        try:
            proveedor = Proveedor.objects.get(rut_empresa=rut_empresa)

            if proveedor.user is None:
                logger.error(f"El proveedor con RUT {rut_empresa} no tiene un usuario asociado.")
                messages.error(request, "Error de configuración de usuario. Contacta a soporte.")
                raise Exception("Usuario no asociado al proveedor.")

            logger.info(f"Verificando contraseña para usuario: {proveedor.user.username}")

            if check_password(password, proveedor.user.password):
                # Forzamos backend explícito
                login(request, proveedor.user, backend='django.contrib.auth.backends.ModelBackend')

                logger.info(f"Login exitoso para proveedor: {proveedor.nombre_empresa} ({proveedor.user.username})")
                messages.success(request, f"¡Bienvenido, {proveedor.nombre_empresa}!")

                target_url = reverse('proveedores:dashboard_proveedor')
                next_param = request.POST.get('next') or request.GET.get('next')

                if next_param:
                    return redirect(next_param)
                else:
                    return redirect(target_url)
            else:
                logger.warning(f"Contraseña incorrecta para: {proveedor.user.username}")
                messages.error(request, "Contraseña o RUT incorrectos.")

        except Proveedor.DoesNotExist:
            logger.warning(f"Intento de login con RUT no registrado: {rut_empresa}")
            messages.error(request, "Usuario (RUT) no encontrado. Por favor, verifica tus datos o regístrate.")
        except Exception as e:
            logger.error(f"ERROR INESPERADO en login de Proveedor: {e}", exc_info=True)
            messages.error(request, "Ocurrió un error inesperado en el servidor. Por favor, intenta de nuevo.")

        return render(request, template_name, {
            'rut_empresa': rut_empresa,
            'email_contacto': email_contacto,
        })

    # GET
    return render(request, template_name, {
        'page_title': 'Acceso Proveedores',
    })


@login_required(login_url='proveedores:login_proveedor')
def proveedor_logout(request):
    """
    Cierra la sesión del proveedor.
    """
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
    return redirect('proveedores:login_proveedor')


# ----------------------------------------------------------------------
# 4. REGISTRO DE NUEVOS PROVEEDORES Y LÓGICA DE APROBACIÓN
# ----------------------------------------------------------------------

def registro_proveedor(request):
    """
    Vista para que una empresa solicite ser un nuevo proveedor.
    Crea un registro pendiente de aprobación por parte de un admin.
    """
    if request.method == 'POST':
        form = ProveedorRegistroForm(request.POST, request.FILES)

        if form.is_valid():
            try:
                form.save()
                messages.success(
                    request,
                    'Su solicitud ha sido enviada con éxito. Será revisada por un administrador.'
                )
                return redirect('proveedores:registro_proveedor')
            except Exception as e:
                logger.error(f"Error al guardar solicitud de proveedor: {e}")
                messages.error(
                    request,
                    'Ocurrió un error inesperado al procesar su solicitud. Por favor, inténtelo de nuevo.'
                )
        else:
            messages.error(request, 'Por favor, corrige los errores en el formulario.')
    else:
        form = ProveedorRegistroForm()

    context = {
        'form': form,
        'tipos_proveedor': TipoProveedor.objects.all(),
        'page_title': 'Solicitud para ser Proveedor',
        'menu_activo': 'registro_proveedor',
    }
    return render(request, 'proveedores/registro_solicitud.html', context)


@transaction.atomic
def transferir_a_proveedor(registro_id, tipo_proveedor_id, crear_usuario=False):
    """
    Lógica de negocio (usada desde el Admin, ej. como acción en el admin site) para:
    - Aprobar la solicitud de ProveedorRegistro.
    - Crear el Proveedor definitivo.
    - (Opcional) Crear el User asociado.
    """
    try:
        registro = ProveedorRegistro.objects.get(id=registro_id, aprobado=False)
        tipo_proveedor = TipoProveedor.objects.get(id=tipo_proveedor_id)

        # Validación extra de unicidad por RUT
        if Proveedor.objects.filter(rut_empresa=registro.rut_empresa).exists():
            raise Exception("RUT ya existe en Proveedores activos. No se puede transferir.")

        user_instance = None
        if crear_usuario:
            username = f"prov_{registro.rut_empresa}_{get_random_string(6)}"
            user_instance = User.objects.create_user(
                username=username,
                email=registro.email_contacto,
                password=get_random_string(16),
            )

        proveedor_nuevo = Proveedor.objects.create(
            user=user_instance,
            nombre_empresa=registro.nombre_empresa,
            rut_empresa=registro.rut_empresa,
            contacto_principal=registro.contacto_principal,
            email_contacto=registro.email_contacto,
            telefono=registro.telefono,
            direccion=registro.direccion,
            tipo=tipo_proveedor,
            activo=True,
        )

        registro.aprobado = True
        registro.save()

        return proveedor_nuevo

    except ProveedorRegistro.DoesNotExist:
        logger.warning(f"Intento de transferir un registro inexistente o ya aprobado: {registro_id}")
        return None
    except TipoProveedor.DoesNotExist:
        logger.error(f"El TipoProveedor con ID {tipo_proveedor_id} no existe.")
        raise
    except Exception as e:
        logger.error(f"Fallo grave en la transferencia de proveedor (ID {registro_id}): {e}")
        raise

