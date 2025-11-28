# clientes/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from .models import MenuSemanal, SuscripcionMenu, MenuSemanalDetalle

from .forms import (
    RegistroClienteForm, 
    ClienteProfileForm,
    LoginClienteForm, 
    ActualizarPerfilForm,
    MenuSemanalForm,
    RecargaSaldoForm
)
from .models import Cliente, Cuenta, MenuSemanal


# ----------------------------------------------------------------------
# VISTA PÁGINA PRINCIPAL
# ----------------------------------------------------------------------

def home_view(request):
    """Vista de la página principal"""
    # Obtener platos populares si los hay
    try:
        from restaurante.models import Plato
        platos_populares = Plato.objects.filter(disponible_hoy=True)[:4]
    except:
        platos_populares = []
    
    context = {
        'platos_populares': platos_populares
    }
    return render(request, 'index.html', context)


# ----------------------------------------------------------------------
# AUTENTICACIÓN
# ----------------------------------------------------------------------

def registro_cliente(request):
    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)
        if form.is_valid():
            try:
                cliente = form.save()
                
                cliente.user.backend = 'django.contrib.auth.backends.ModelBackend'
                
                login(request, cliente.user)
                
                messages.success(request, '¡Cuenta creada exitosamente! Bienvenido a Sabores.')
                return redirect('clientes:dashboard_cliente')
                
            except Exception as e:
                messages.error(request, f'Error al crear la cuenta: {str(e)}')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        form = RegistroClienteForm()
    
    return render(request, 'clientes/registro.html', {'form': form})


def login_view(request):
    """
    Vista para el inicio de sesión usando email como username
    """
    if request.user.is_authenticated:
        # Si ya está logeado, redirigir según rol
        if request.user.is_staff:
            return redirect('restaurante:dashboard_admin')
        else:
            try:
                cliente = request.user.cliente_perfil
                return redirect('clientes:dashboard_cliente')
            except Cliente.DoesNotExist:
                messages.warning(request, 'Por favor completa tu perfil de cliente.')
                return redirect('clientes:completar_perfil')
    
    if request.method == 'POST':
        email = request.POST.get('username')
        password = request.POST.get('password')
        remember = request.POST.get('remember', False)
        
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            login(request, user)

            # Si no marcó "recordar", la sesión expira al cerrar el navegador
            if not remember:
                request.session.set_expiry(0)

            # Redirigir según rol
            if user.is_staff:
                messages.success(request, f'¡Bienvenido Admin {user.username}!')
                return redirect('restaurante:dashboard_admin')
            else:
                try:
                    cliente = user.cliente_perfil
                    messages.success(request, f'¡Bienvenido {user.first_name or user.username}!')
                    return redirect('clientes:dashboard_cliente')
                except Cliente.DoesNotExist:
                    messages.warning(request, 'Por favor completa tu perfil de cliente.')
                    return redirect('clientes:completar_perfil')
        else:
            messages.error(request, 'Email o contraseña incorrectos')
    
    return render(request, 'clientes/login.html')

def logout_view(request):
    """Vista para cerrar sesión"""
    if request.user.is_authenticated:
        nombre = request.user.first_name or 'Usuario'
        logout(request)
        messages.success(request, f'Hasta pronto, {nombre}. Sesión cerrada.')
    return redirect('clientes:home_cliente')

def password_reset_view(request):
    """Vista para solicitar restablecimiento de contraseña"""
    from django.contrib.auth.views import PasswordResetView
    class CustomPasswordResetView(PasswordResetView):
        template_name = 'clientes/password_reset.html'
        email_template_name = 'clientes/password_reset_email.html'
        subject_template_name = 'clientes/password_reset_subject.txt'
        success_url = '/clientes/login.html'  # Redirigir al login después de enviar el email

    view = CustomPasswordResetView.as_view()
    return view(request)


# ----------------------------------------------------------------------
# PERFIL DEL CLIENTE
# ----------------------------------------------------------------------

@login_required
def perfil_view(request):
    """
    Vista del perfil del cliente (solo lectura con opción de editar)
    """
    try:
        cliente = request.user.cliente_perfil
    except ObjectDoesNotExist:
        # Si no tiene perfil, redirigir a completarlo
        messages.info(
            request, 
            '📝 Completa tu perfil para acceder a todas las funcionalidades.'
        )
        return redirect('clientes:completar_perfil')
    
    context = {
        'cliente': cliente
    }
    return render(request, 'clientes/perfil.html', context)



# ----------------------------------------------------------------------
# CUENTA Y SALDO
# ----------------------------------------------------------------------
@login_required
def cuenta_view(request):
    """
    Vista del estado de cuenta y saldo del usuario
    """
    try:
        cliente = request.user.cliente_perfil
        cuenta = cliente.cuenta
        
        if not cuenta:
            messages.warning(request, 'No tienes una cuenta activa.')
            return redirect('clientes:dashboard_cliente')
        
        # Calcular consumo del mes actual
        from pedidos.models import Pedido
        from django.db.models import Sum
        
        consumo_mes = Pedido.objects.filter(
            cliente=cliente,
            fecha_pedido__month=timezone.now().month,
            fecha_pedido__year=timezone.now().year,
            estado__in=['pendiente', 'confirmado', 'en_preparacion', 'en_ruta', 'entregado']
        ).aggregate(
            total=Sum('total')
        )['total'] or 0
        
        total_pedidos = Pedido.objects.filter(cliente=cliente).count()
        
        pedidos_recientes = Pedido.objects.filter(
            cliente=cliente
        ).order_by('-fecha_pedido')[:5]
        
        # Obtener historial de transacciones
        transacciones_recientes = cuenta.transacciones.all()[:10]
        
        # Calcular porcentaje de uso
        limite_mensual = 100000
        porcentaje_uso = min(
            (float(consumo_mes) / limite_mensual * 100) if limite_mensual > 0 else 0,
            100
        )
        
        context = {
            'cliente': cliente,
            'cuenta': cuenta,
            'saldo_disponible': cuenta.saldo_disponible,
            'consumo_mes': consumo_mes,
            'porcentaje_uso': porcentaje_uso,
            'total_pedidos': total_pedidos,
            'pedidos_recientes': pedidos_recientes,
            'transacciones_recientes': transacciones_recientes,
            'ultima_recarga': transacciones_recientes.filter(tipo='recarga').first() if transacciones_recientes else None,
        }
        
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil.')
        return redirect('clientes:home_cliente')
    
    return render(request, 'clientes/cuenta.html', context)


# ----------------------------------------------------------------------
# MENÚ SEMANAL
# ----------------------------------------------------------------------

@login_required
def menu_semanal_view(request):
    """
    Vista para configurar el menú semanal del cliente
    """
    try:
        cliente = request.user.cliente_perfil
        
        # Obtener o crear configuración de menú
        menu_config, created = MenuSemanal.objects.get_or_create(
            cliente=cliente
        )
        
        if request.method == 'POST':
            form = MenuSemanalForm(
                request.POST,
                instance=menu_config,
                cliente=cliente
            )
            
            if form.is_valid():
                form.save()
                messages.success(request, 'Menú semanal actualizado correctamente')
                return redirect('menu_semanal_cliente')
            else:
                messages.error(request, 'Error al guardar la configuración')
        else:
            form = MenuSemanalForm(
                instance=menu_config,
                cliente=cliente
            )
        
        # Obtener platos disponibles
        try:
            from restaurante.models import Plato
            platos_disponibles = Plato.objects.filter(disponible_hoy=True)
        except:
            platos_disponibles = []
        
        context = {
            'form': form,
            'menu_config': menu_config,
            'platos_disponibles': platos_disponibles
        }
        
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil.')
        return redirect('clientes:home_cliente')
    
    return render(request, 'clientes/menu_semanal.html', context)


# ----------------------------------------------------------------------
# ADMINISTRACIÓN (Solo staff)
# ----------------------------------------------------------------------
@login_required
def recargar_saldo_view(request, cliente_id):
    """
    Vista para que el administrador recargue saldo a un cliente
    Solo accesible por staff
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para esta acción')
        return redirect('clientes:home_cliente')
    
    cliente = get_object_or_404(Cliente, id=cliente_id)
    
    if request.method == 'POST':
        form = RecargaSaldoForm(request.POST)
        
        if form.is_valid():
            monto = form.cleaned_data['monto']
            comentario = form.cleaned_data.get('comentario', '')
            
            # Verificar que el cliente tenga cuenta
            if not cliente.cuenta:
                # Crear cuenta si no existe
                cuenta = Cuenta.objects.create()
                cliente.cuenta = cuenta
                cliente.save()
            
            # Registrar la recarga con historial
            nuevo_saldo = cliente.cuenta.registrar_transaccion(
                tipo='recarga',
                monto=monto,
                descripcion=comentario or f'Recarga administrativa por {request.user.username}',
                usuario=request.user
            )
            
            messages.success(
                request,
                f'✓ Se recargaron ${monto:,.0f} a la cuenta de {cliente.user.get_full_name()}. Nuevo saldo: ${nuevo_saldo:,.0f}'
            )
            
            return redirect('admin:clientes_cliente_change', cliente.id)
        else:
            messages.error(request, 'Formulario inválido')
    else:
        form = RecargaSaldoForm()
    
    context = {
        'form': form,
        'cliente': cliente
    }
    return render(request, 'clientes/recargar_saldo.html', context)



@login_required
def dashboard_cliente(request):
    """
    Dashboard principal del cliente
    """
    # Verificar si el usuario tiene perfil de cliente
    try:
        cliente = request.user.cliente_perfil
    except ObjectDoesNotExist:
        # Si no tiene perfil, redirigir a completarlo
        messages.warning(
            request,
            '⚠️ Necesitas completar tu perfil antes de continuar.'
        )
        return redirect('clientes:completar_perfil')
    
    # Obtener estadísticas del cliente
    from pedidos.models import Pedido
    
    pedidos_totales = Pedido.objects.filter(cliente=cliente).count()
    pedidos_pendientes = Pedido.objects.filter(
        cliente=cliente, 
        estado__in=['pendiente', 'confirmado', 'en_preparacion']
    ).count()
    pedidos_completados = Pedido.objects.filter(
        cliente=cliente, 
        estado='entregado'
    ).count()
    
    # Últimos pedidos
    ultimos_pedidos = Pedido.objects.filter(cliente=cliente).order_by('-fecha_pedido')[:5]
    
    context = {
        'cliente': cliente,
        'pedidos_totales': pedidos_totales,
        'pedidos_pendientes': pedidos_pendientes,
        'pedidos_completados': pedidos_completados,
        'ultimos_pedidos': ultimos_pedidos,
    }
    
    return render(request, 'clientes/dashboard.html', context)

@login_required
def completar_perfil(request):
    """
    Permite a un usuario autenticado crear o actualizar su perfil de Cliente.
    Los administradores (staff) también pueden crear su perfil de cliente.
    """
    try:
        # Intenta obtener el perfil existente
        cliente_instance = request.user.cliente_perfil 
    except ObjectDoesNotExist:
        # Si no existe, usamos None para crear uno nuevo
        cliente_instance = None 

    # Manejar la solicitud POST (envío del formulario)
    if request.method == 'POST':
        # Pasar la instancia existente (o None) y los datos POST al formulario
        form = ClienteProfileForm(request.POST, instance=cliente_instance)
        
        if form.is_valid():
            # No guardamos directamente, usamos commit=False para poder añadir el User
            nuevo_perfil = form.save(commit=False)
            
            # Asignar el usuario actual al perfil
            nuevo_perfil.user = request.user
            
            # Guardar el perfil (ya sea creando uno nuevo o actualizando el existente)
            nuevo_perfil.save()
            
            if cliente_instance:
                messages.success(
                    request, 
                    '✓ Perfil actualizado exitosamente.'
                )
            else:
                messages.success(
                    request, 
                    '✓ ¡Perfil de cliente completado exitosamente! Ya puedes realizar pedidos.'
                )
            
            # Redirigir según el tipo de usuario
            if request.user.is_staff:
                return redirect('restaurante:dashboard_admin')
            else:
                return redirect('clientes:dashboard_cliente')
        else:
            # Si la validación falla (ej. RUT ya existe)
            messages.error(
                request, 
                '❌ Hubo errores en el formulario. Por favor, revísalos.'
            )
    else:
        # Manejar la solicitud GET (mostrar el formulario)
        # Pasar la instancia existente para precargar los datos si ya existen
        form = ClienteProfileForm(instance=cliente_instance)
    
    context = {
        'form': form,
        'creando_perfil': cliente_instance is None,  # Usado en la plantilla
        'es_admin': request.user.is_staff  # Para ajustar mensajes
    }
    
    return render(request, 'clientes/completar_perfil.html', context)


#___________________________________________________________________________________________#

@login_required
def ver_menus_disponibles(request):
    """
    Vista para que el cliente vea los menús semanales disponibles
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.warning(request, 'Completa tu perfil primero.')
        return redirect('clientes:completar_perfil')
    
    # Obtener menús vigentes y activos
    hoy = timezone.now().date()
    menus_disponibles = MenuSemanal.objects.filter(
        activo=True,
        fecha_inicio__lte=hoy,
        fecha_fin__gte=hoy
    ).order_by('fecha_inicio')
    
    # Ver si el cliente ya tomó algún menú
    menus_tomados = SuscripcionMenu.objects.filter(
        cliente=cliente,
        activo=True
    ).values_list('menu_id', flat=True)
    
    context = {
        'menus_disponibles': menus_disponibles,
        'menus_tomados': list(menus_tomados),
        'cliente': cliente,
    }
    return render(request, 'clientes/menus_disponibles.html', context)


@login_required
def detalle_menu(request, menu_id):
    """
    Detalle de un menú semanal específico - VERSION DEBUG
    """
    # DEBUG: Verificar que la vista se ejecuta
    print("=" * 50)
    print(f"DEBUG: Vista detalle_menu ejecutada")
    print(f"DEBUG: menu_id = {menu_id}")
    print(f"DEBUG: Usuario = {request.user}")
    print("=" * 50)
    
    # Verificar cliente
    try:
        cliente = request.user.cliente_perfil
        print(f"DEBUG: Cliente encontrado = {cliente}")
    except Cliente.DoesNotExist:
        print("DEBUG: Cliente NO existe - Redirigiendo")
        messages.warning(request, 'Completa tu perfil primero.')
        return redirect('clientes:completar_perfil')
    except AttributeError as e:
        print(f"DEBUG: Error AttributeError = {e}")
        from django.http import HttpResponse
        return HttpResponse(f"Error: No tienes perfil de cliente. {e}")
    
    # Obtener menú
    print(f"DEBUG: Buscando menú con ID={menu_id}")
    try:
        menu = MenuSemanal.objects.get(id=menu_id, activo=True)
        print(f"DEBUG: Menú encontrado = {menu.nombre}")
    except MenuSemanal.DoesNotExist:
        print(f"DEBUG: Menú con ID {menu_id} NO existe")
        from django.http import HttpResponse
        return HttpResponse(f"El menú con ID {menu_id} no existe o no está activo")
    
    # Verificar suscripción
    print(f"DEBUG: Verificando suscripción...")
    ya_suscrito = SuscripcionMenu.objects.filter(
        cliente=cliente,
        menu=menu,
        activo=True
    ).exists()
    print(f"DEBUG: Ya suscrito = {ya_suscrito}")
    
    # Obtener platos por día
    print(f"DEBUG: Obteniendo platos por día...")
    detalles_por_dia = {}
    for dia_value, dia_nombre in MenuSemanalDetalle.DIAS_SEMANA:
        platos = menu.detalles.filter(dia_semana=dia_value).order_by('orden')
        detalles_por_dia[dia_nombre] = platos
        print(f"DEBUG: {dia_nombre} tiene {platos.count()} platos")
    
    print(f"DEBUG: Total días con datos = {len(detalles_por_dia)}")
    
    context = {
        'menu': menu,
        'detalles_por_dia': detalles_por_dia,
        'ya_suscrito': ya_suscrito,
        'cliente': cliente,
    }
    
    print(f"DEBUG: Context preparado, renderizando template...")
    print(f"DEBUG: Template path = clientes/detalle_menu.html")
    
    try:
        response = render(request, 'clientes/detalle_menu.html', context)
        print(f"DEBUG: Template renderizado exitosamente")
        return response
    except Exception as e:
        print(f"DEBUG: ERROR al renderizar template = {e}")
        import traceback
        traceback.print_exc()
        from django.http import HttpResponse
        return HttpResponse(f"Error al renderizar template: {e}")


@login_required
def tomar_menu(request, menu_id):
    """
    El cliente toma (suscribe) un menú semanal y se crea un pedido automáticamente
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil.')
        return redirect('clientes:completar_perfil')
    
    menu = get_object_or_404(MenuSemanal, id=menu_id, activo=True)
    
    # Verificar si ya lo tomó
    if SuscripcionMenu.objects.filter(cliente=cliente, menu=menu, activo=True).exists():
        messages.warning(request, 'Ya has tomado este menú.')
        return redirect('clientes:ver_menus_disponibles')
    
    if request.method == 'POST':
        from pedidos.models import Pedido, DetallePedido
        from django.db import transaction
        
        # Obtener datos del formulario
        tipo_entrega = request.POST.get('tipo_entrega', 'domicilio')
        direccion_entrega = request.POST.get('direccion_entrega', cliente.direccion)
        comuna = request.POST.get('comuna', cliente.comuna)
        region = request.POST.get('region', cliente.region)
        metodo_pago = request.POST.get('metodo_pago', 'efectivo')
        
        with transaction.atomic():
            # Crear el pedido
            pedido = Pedido.objects.create(
                cliente=cliente,
                tipo_entrega=tipo_entrega,
                direccion_entrega=direccion_entrega,
                comuna=comuna,
                region=region,
                metodo_pago=metodo_pago,
                observaciones=f"Pedido de Menú Semanal: {menu.nombre}",
                estado='pendiente'
            )
            
            # Agregar todos los platos del menú como detalles
            for detalle_menu in menu.detalles.all():
                DetallePedido.objects.create(
                    pedido=pedido,
                    plato=detalle_menu.plato,
                    cantidad=1,
                    precio_unitario=detalle_menu.plato.precio,
                    subtotal=detalle_menu.plato.precio
                )
            
            # Establecer el precio total del menú
            pedido.subtotal = menu.precio_total
            pedido.total = menu.precio_total
            pedido.save()
            
            # Crear suscripción
            suscripcion = SuscripcionMenu.objects.create(
                cliente=cliente,
                menu=menu,
                pedido=pedido,
                activo=True
            )
            
            # Procesar pago si es con cuenta
            if metodo_pago == 'cuenta':
                if not cliente.cuenta:
                    raise ValueError('No tienes una cuenta activa')
                
                if not cliente.cuenta.tiene_saldo_suficiente(pedido.total):
                    raise ValueError(f'Saldo insuficiente. Necesitas ${pedido.total:,.0f}')
                
                cliente.cuenta.registrar_transaccion(
                    tipo='pago',
                    monto=pedido.total,
                    descripcion=f'Pago de Menú Semanal: {menu.nombre}',
                    pedido=pedido,
                    usuario=request.user
                )
            
            messages.success(
                request,
                f'✓ ¡Menú "{menu.nombre}" agregado exitosamente! Pedido #{pedido.id} creado.'
            )
            return redirect('pedidos:detalle_pedido', pedido_id=pedido.id)
    
    context = {
        'menu': menu,
        'cliente': cliente,
    }
    return render(request, 'clientes/confirmar_menu.html', context)
