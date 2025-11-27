from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout 
from django.contrib.auth.hashers import check_password
from django.core.exceptions import ObjectDoesNotExist 
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
import logging
logger = logging.getLogger(__name__)

# Importamos los modelos de esta aplicación y de otras apps
from .models import Proveedor, TipoProveedor, ProveedorRegistro
# Asumimos que la Categoría y Plato vienen de 'restaurante'
from restaurante.models import Plato 
# Asumimos que los Forms necesarios existen en proveedores/forms.py
from .forms import ProveedorForm, OfertaPlatoFormset, ProveedorRegistroForm
from django.db import transaction



# ----------------------------------------------------------------------
# VISTAS DE GESTIÓN ADMINISTRATIVA (ADMINISTRADOR) - CUBRE F.1
# ----------------------------------------------------------------------

@login_required
# @role_required('administrador') # Asumimos validación de roles de Admin
def lista_proveedores(request):
    """
    Lista todos los proveedores registrados en el sistema.
    Permite al administrador consultar y filtrar (F.1).
    """
    proveedores = Proveedor.objects.all().order_by('nombre_empresa')
    busqueda = request.GET.get('busqueda')

    if busqueda:
        # Filtra por nombre, RUT o email del proveedor
        proveedores = proveedores.filter(
            Q(nombre_empresa__icontains=busqueda) | 
            Q(rut_empresa__icontains=busqueda) |
            Q(email_contacto__icontains=busqueda)
        )
        
    context = {
        'proveedores': proveedores,
    }
    return render(request, 'proveedores/lista_proveedores.html', context)


@login_required
# @role_required('administrador') 
def crear_editar_proveedor(request, proveedor_id=None):
    """
    Permite al administrador crear un nuevo proveedor o editar uno existente (F.1).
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


# ----------------------------------------------------------------------
# VISTAS DE INTERFAZ DEL PROVEEDOR - CUBRE F.3 (INFORMAR DISPONIBILIDAD)
# ----------------------------------------------------------------------

@login_required
# @role_required('proveedor') # Asumimos validación de rol de Proveedor
def panel_oferta_proveedor(request):
    """
    Permite al proveedor gestionar la oferta de sus platos, 
    actualizando precio, stock y disponibilidad (F.3).
    """
    # 1. Obtener la instancia del proveedor asociado al usuario logueado
    try:
        proveedor = request.user.proveedor_perfil
    except Proveedor.DoesNotExist:
        messages.error(request, "No tienes un perfil de proveedor asociado.")
        return redirect('clientes:login_cliente') # Redirigir a inicio o error

    # 2. Obtener todos los platos vinculados a este proveedor
    platos = Plato.objects.filter(proveedor=proveedor)
    
    # El Formset maneja la edición de los campos del modelo Plato para múltiples instancias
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
    }
    return render(request, 'proveedores/panel_oferta.html', context)

# ----------------------------------------------------------------------
# NOTA: FALTA el views.py para la aplicación 'repartidores'.
# ----------------------------------------------------------------------


@login_required
def agregar_proveedor_view(request):
    return render(request, 'proveedores/agregar_proveedor.html')


@login_required
def editar_proveedor_view_simple(request, pk):
    """
    Vista que permite al usuario autenticado editar su propio perfil de proveedor.
    Maneja la excepción si el perfil OneToOne no existe.
    """
    try:
        # Intenta acceder al perfil del proveedor a través del usuario.
        # Asumo que el related_name es 'proveedor_perfil'
        proveedor = get_object_or_404(Proveedor, pk=pk)
        
    # Captura ObjectDoesNotExist, que cubre tanto la base como RelatedObjectDoesNotExist
    except ObjectDoesNotExist:
        messages.error(request, 'No tienes un perfil de proveedor asociado. Por favor, crea uno primero.')
        # Redirige a una página donde el usuario pueda crear el perfil
        return redirect('proveedores:crear_perfil') 
    
    
    if request.method == 'POST':
        # Instancia del formulario con los datos POST y la instancia existente del proveedor
        form = ProveedorForm(request.POST, instance=proveedor)
        
        if form.is_valid():
            form.save()
            messages.success(request, '¡Datos del proveedor actualizados exitosamente!')
            return redirect('proveedores:dashboard_proveedor')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        # Crea la instancia del formulario precargado con los datos del proveedor
        form = ProveedorForm(instance=proveedor)
    
    context = {
        'form': form,
        'proveedor': proveedor,
    }
    
    return render(request, 'proveedores/editar_proveedor.html', context)

@login_required
def ofertas_proveedor_view(request):
    return render(request, 'proveedores/ofertas_proveedor.html')

logger = logging.getLogger(__name__)
@require_http_methods(["GET", "POST"])

@require_http_methods(["GET", "POST"])
def proveedor_login(request):
    """
    Maneja la lógica de inicio de sesión para proveedores.
    """
    template_name = 'proveedores/login.html'
    rut_empresa = ''
    email_contacto = ''

    if request.method == 'POST':
        # 1. Obtener y limpiar datos
        rut_empresa = request.POST.get('rut_empresa', '').strip()
        password = request.POST.get('password', '').strip()
        email_contacto = request.POST.get('email_contacto', '').strip().lower()

        # 2. Validar que los campos críticos no estén vacíos
        if not rut_empresa or not password:
            messages.error(request, "El RUT y la contraseña son obligatorios.")
            return render(request, template_name, {
                'rut_empresa': rut_empresa,
                'email_contacto': email_contacto
            })

        try:
            # 3. Buscar el registro de proveedor (sigue siendo necesario para validar el RUT)
            # proveedor_registro = ProveedorRegistro.objects.get(rut_empresa=rut_empresa)
            # NOTA: Esta línea ya no es estrictamente necesaria si Proveedor tiene rut_empresa,
            # pero la mantenemos para usarla en el caso de que la búsqueda falle.
            
            # 💥 CORRECCIÓN CRÍTICA: Buscar Proveedor por el campo 'rut_empresa' directamente.
            # Esto evita el error FieldError: 'Cannot resolve keyword 'registro''
            proveedor = Proveedor.objects.get(rut_empresa=rut_empresa)
            
            # 4. Verificar contraseña
            if proveedor.user is None:
                logger.error(f"⚠️ El proveedor con RUT {rut_empresa} no tiene un usuario asociado.")
                messages.error(request, "Error de configuración de usuario. Contacta a soporte.")
                raise Exception("Usuario no asociado al proveedor.")

            logger.info(f"🔐 Verificando contraseña para usuario: {proveedor.user.username}")
            
            if check_password(password, proveedor.user.password):
                
                # Solución al ValueError de múltiples backends
                login(request, proveedor.user, backend='django.contrib.auth.backends.ModelBackend') 
                
                logger.info(f"✅ Login exitoso para proveedor: {proveedor.nombre_empresa} ({proveedor.user.username})")
                messages.success(request, f"¡Bienvenido, {proveedor.nombre_empresa}!")
                
                # 5. Lógica de Redirección
                target_url = reverse('proveedores:dashboard_proveedor')
                next_param = request.POST.get('next') or request.GET.get('next')
                
                if next_param:
                    return redirect(next_param)
                else:
                    return redirect(target_url) 

            else:
                logger.warning(f"❌ Contraseña incorrecta para: {proveedor.user.username}")
                messages.error(request, "Contraseña o RUT incorrectos.")
            
        # Cambiamos ProveedorRegistro.DoesNotExist a Proveedor.DoesNotExist, ya que estamos 
        # consultando directamente Proveedor.
        except Proveedor.DoesNotExist:
            logger.warning(f"❌ Intento de login con RUT no registrado: {rut_empresa}")
            messages.error(request, "Usuario (RUT) no encontrado. Por favor, verifica tus datos o regístrate.")
        
        except Exception as e:
            # Captura cualquier otro error inesperado (incluyendo si Proveedor.user es None)
            logger.error(f"❌ ERROR INESPERADO GENERAL EN LOGIN de Proveedor: {e}", exc_info=True)
            messages.error(request, "Ocurrió un error inesperado en el servidor. Por favor, intenta de nuevo.")
        
        # Fallback si el login falla por cualquier motivo
        return render(request, template_name, {
            'rut_empresa': rut_empresa,
            'email_contacto': email_contacto
        })
    
    # 6. Manejo de Solicitud GET
    return render(request, template_name, {
        'page_title': 'Acceso Proveedores'
    })

@login_required(login_url='proveedores:login_proveedor')
def proveedor_logout(request):
    """
    Cierra la sesión del proveedor.
    """
    logout(request)
    messages.info(request, "Has cerrado sesión correctamente.")
    return redirect('proveedores:login_proveedor')



@login_required(login_url='proveedores:login_proveedor')
def proveedor_dashboard(request):
    """
    Dashboard principal para el proveedor.
    Verifica que tenga un perfil de Proveedor activo.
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
            'menu_activo': 'dashboard'
        }
        return render(request, 'proveedores/dashboard.html', context)
        
    except Proveedor.DoesNotExist:
        messages.error(request, "Acceso no autorizado. No tienes un perfil de proveedor registrado.")
        logout(request)
        return redirect('proveedores:login_proveedor')

# --- Vistas de Gestión ---

@login_required(login_url='proveedores:login_proveedor')
def lista_proveedores(request):
    """
    Vista para mostrar la lista de todos los proveedores activos (solo accesible por staff o por el propio proveedor si es necesario).
    """
    # Esta vista generalmente sería para staff o para un rol de administración.
    # Por ahora, solo requiere login, la restricción de rol debe ir en los decoradores o en el template.
    proveedores = Proveedor.objects.filter(activo=True).select_related('user', 'tipo').order_by('nombre_empresa')
    
    context = {
        'proveedores': proveedores,
        'page_title': 'Lista de Proveedores Registrados',
        'menu_activo': 'lista_proveedores'
    }
    return render(request, 'proveedores/lista_proveedores.html', context)


# ----------------------------------------------------------------------
def registro_proveedor(request):
    """
    Vista para que una empresa solicite ser un nuevo proveedor.
    """
    if request.method == 'POST':
        form = ProveedorRegistroForm(request.POST, request.FILES)  # ¡IMPORTANTE: request.FILES!
        
        if form.is_valid():
            try:
                form.save() 
                messages.success(request, 'Su solicitud ha sido enviada con éxito. Será revisada por un administrador.')
                return redirect('proveedores:registro_proveedor')  # Redirige a la misma página para ver el mensaje
            except Exception as e:
                logger.error(f"Error al guardar solicitud de proveedor: {e}")
                messages.error(request, 'Ocurrió un error inesperado al procesar su solicitud. Por favor, inténtelo de nuevo.')
        else:
            # Los errores se mostrarán automáticamente en el template
            messages.error(request, 'Por favor, corrige los errores en el formulario.')
    else:
        form = ProveedorRegistroForm()
        
    context = {
        'form': form,
        'tipos_proveedor': TipoProveedor.objects.all(),  # ¡ESTO ES CRÍTICO!
        'page_title': 'Solicitud para ser Proveedor',
        'menu_activo': 'registro_proveedor'
    }
    return render(request, 'proveedores/registro_solicitud.html', context)


# --- LÓGICA DE NEGOCIO (Usada por el Admin para APROBAR) ---
# Esta función manejaría el proceso de transferencia y corrección de los datos.

@transaction.atomic
def transferir_a_proveedor(registro_id, tipo_proveedor_id, crear_usuario=False):
    """
    Función que maneja la lógica de negocio para aprobar una solicitud, 
    crear el Proveedor definitivo y marcar la solicitud como aprobada. 
    Se ejecuta típicamente como una Acción de Admin (admin action).
    
    NOTA: Las validaciones de unicidad deben estar aquí también para ser robustas.
    """
    try:
        # 1. Obtener los objetos necesarios
        registro = ProveedorRegistro.objects.get(id=registro_id, aprobado=False)
        tipo_proveedor = TipoProveedor.objects.get(id=tipo_proveedor_id)
        
        # 2. Re-verificación de Integridad Crítica (por si hay concurrencia)
        if Proveedor.objects.filter(rut_empresa=registro.rut_empresa).exists():
            raise Exception("RUT ya existe en Proveedores Activos. No se puede transferir.")

        # 3. Crear usuario (opcional)
        user_instance = None
        if crear_usuario:
            # Generar un nombre de usuario seguro y aleatorio
            username = f"prov_{registro.rut_empresa}_{get_random_string(6)}"
            
            # Crear el usuario de Django, la contraseña es random y debe enviarse por email
            user_instance = User.objects.create_user(
                username=username,
                email=registro.email_contacto,
                password=get_random_string(16)
            )
        
        # 4. Crear el Proveedor definitivo (usando datos del registro)
        proveedor_nuevo = Proveedor.objects.create(
            user=user_instance,
            nombre_empresa=registro.nombre_empresa,
            rut_empresa=registro.rut_empresa,
            contacto_principal=registro.contacto_principal,
            email_contacto=registro.email_contacto,
            telefono=registro.telefono,
            direccion=registro.direccion,
            tipo=tipo_proveedor, # Asignación de FK obligatoria
            activo=True 
        )
        
        # 5. Marcar la solicitud como aprobada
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
        # La transacción atómica asegura que si falla aquí, todo se revierte
        raise