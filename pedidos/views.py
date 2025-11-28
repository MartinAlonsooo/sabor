# pedidos/views.py - ORGANIZADO Y LIMPIO
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.db import transaction
from django.core.exceptions import ObjectDoesNotExist
import json


from .models import Pedido, DetallePedido
from restaurante.models import Plato
from clientes.models import Cliente
from .forms import PedidoEstadoForm, AsignarRepartidorForm


# ==================== VISTAS PARA CLIENTES ====================

@login_required
def mis_pedidos(request):
    """
    Lista de pedidos del cliente autenticado con filtros y estadísticas.
    """
    try:
        # Verificar que el usuario tenga perfil de cliente
        cliente = request.user.cliente_perfil
        
        # Obtener todos los pedidos del cliente
        pedidos = Pedido.objects.filter(cliente=cliente).select_related('cliente').prefetch_related('detalles').order_by('-fecha_pedido')
        
        # Filtros
        estado_filtro = request.GET.get('estado', '')
        fecha_desde = request.GET.get('fecha_desde', '')
        fecha_hasta = request.GET.get('fecha_hasta', '')
        busqueda = request.GET.get('q', '')
        
        # Aplicar filtro por estado
        if estado_filtro:
            pedidos = pedidos.filter(estado=estado_filtro)
        
        # Aplicar filtro por fecha
        if fecha_desde:
            pedidos = pedidos.filter(fecha_pedido__gte=fecha_desde)
        if fecha_hasta:
            pedidos = pedidos.filter(fecha_pedido__lte=fecha_hasta)
        
        # Búsqueda por ID de pedido
        if busqueda:
            pedidos = pedidos.filter(
                Q(id__icontains=busqueda) | 
                Q(notas__icontains=busqueda)
            )
        
        # Calcular estadísticas
        total_pedidos = pedidos.count()
        pedidos_pendientes = pedidos.filter(estado__in=['pendiente', 'confirmado']).count()
        pedidos_en_proceso = pedidos.filter(estado__in=['en_preparacion', 'en_camino']).count()
        pedidos_completados = pedidos.filter(estado='entregado').count()
        pedidos_cancelados = pedidos.filter(estado='cancelado').count()
        
        # Total gastado
        total_gastado = pedidos.filter(estado__in=['confirmado', 'en_preparacion', 'en_camino', 'entregado']).aggregate(
            total=Sum('total')
        )['total'] or 0
        
        # Agregar información adicional a cada pedido
        for pedido in pedidos:
            # Contar items del pedido
            pedido.total_items = pedido.detalles.aggregate(total=Sum('cantidad'))['total'] or 0
            
            # Estado badge color
            pedido.estado_color = {
                'pendiente': 'warning',
                'confirmado': 'info',
                'en_preparacion': 'primary',
                'en_camino': 'primary',
                'entregado': 'success',
                'cancelado': 'danger'
            }.get(pedido.estado, 'secondary')
            
            # Puede cancelar (solo si está pendiente o confirmado)
            pedido.puede_cancelar = pedido.estado in ['pendiente', 'confirmado']
        
        context = {
            'pedidos': pedidos,
            'cliente': cliente,
            'estados_choices': Pedido.ESTADOS_CHOICES,
            'estado_filtro': estado_filtro,
            'fecha_desde': fecha_desde,
            'fecha_hasta': fecha_hasta,
            'busqueda': busqueda,
            # Estadísticas
            'total_pedidos': total_pedidos,
            'pedidos_pendientes': pedidos_pendientes,
            'pedidos_en_proceso': pedidos_en_proceso,
            'pedidos_completados': pedidos_completados,
            'pedidos_cancelados': pedidos_cancelados,
            'total_gastado': total_gastado,
        }
        
        return render(request, 'pedidos/mis_pedidos.html', context)
        
    except ObjectDoesNotExist:
        messages.warning(
            request, 
            '📝 ¡Bienvenido! Antes de hacer pedidos, necesitamos que completes tu información de cliente y dirección.'
        )
        return redirect('clientes:completar_perfil')
    
@login_required
def detalle_pedido(request, pedido_id):
    """
    Detalle de un pedido específico para el CLIENTE
    """
    try:
        cliente = request.user.cliente_perfil
        pedido = get_object_or_404(Pedido, id=pedido_id, cliente=cliente)
        detalles = DetallePedido.objects.filter(pedido=pedido)
        
        context = {
            'pedido': pedido,
            'detalles': detalles,
        }
        return render(request, 'pedidos/detalle_pedido.html', context)
    except:
        messages.error(request, 'No tienes permiso para ver este pedido.')
        return redirect('pedidos:mis_pedidos')


@login_required
def seguimiento_pedido(request, pedido_id):
    """
    Seguimiento en tiempo real del pedido (mapa, estado)
    """
    try:
        cliente = request.user.cliente_perfil
        pedido = get_object_or_404(Pedido, id=pedido_id, cliente=cliente)
        
        context = {
            'pedido': pedido,
        }
        return render(request, 'pedidos/seguimiento.html', context)
    except:
        messages.error(request, 'No tienes permiso para ver este pedido.')
        return redirect('mis_pedidos')


@login_required
def crear_pedido(request):
    """
    Vista para crear un nuevo pedido
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.warning(request, 'Debes completar tu perfil antes de realizar pedidos.')
        return redirect('clientes:completar_perfil')
    
    if request.method == 'POST':
        try:
            carrito_json = request.POST.get('carrito_data')
            if not carrito_json:
                messages.error(request, 'No hay productos en el carrito.')
                return redirect('pedidos:crear_pedido')
            
            carrito = json.loads(carrito_json)
            
            if not carrito:
                messages.error(request, 'No hay productos en el carrito.')
                return redirect('pedidos:crear_pedido')
            
            metodo_pago = request.POST.get('metodo_pago', 'efectivo')
            
            # ✅ OBTENER Y VALIDAR LA FECHA
            fecha_entrega = request.POST.get('fecha_entrega')
            if not fecha_entrega:
                fecha_entrega = None
            
            with transaction.atomic():
                # Crear el pedido
                pedido = Pedido.objects.create(
                    cliente=cliente,
                    tipo_entrega=request.POST.get('tipo_entrega', 'domicilio'),
                    direccion_entrega=request.POST.get('direccion_entrega', ''),
                    comuna=request.POST.get('comuna', ''),
                    region=request.POST.get('region', ''),
                    fecha_entrega=fecha_entrega,  # ✅ Ahora es seguro
                    hora_entrega=request.POST.get('hora_entrega', ''),
                    referencia=request.POST.get('referencia', ''),
                    metodo_pago=metodo_pago,
                    observaciones=request.POST.get('observaciones', ''),
                    estado='pendiente'
                )
                
                # Crear los detalles del pedido
                from restaurante.models import Plato
                for item in carrito:
                    plato = Plato.objects.get(id=item['id'])
                    DetallePedido.objects.create(
                        pedido=pedido,
                        plato=plato,
                        cantidad=item['cantidad'],
                        precio_unitario=plato.precio,
                        subtotal=plato.precio * item['cantidad']
                    )
                
                # Calcular totales
                pedido.calcular_total()
                
                # 💰 PROCESAR EL PAGO SI ES CON CUENTA
                if metodo_pago == 'cuenta':
                    if not cliente.cuenta:
                        raise ValueError('No tienes una cuenta activa')
                    
                    if not cliente.cuenta.tiene_saldo_suficiente(pedido.total):
                        raise ValueError(f'Saldo insuficiente. Necesitas ${pedido.total:,.0f} pero solo tienes ${cliente.cuenta.saldo_disponible:,.0f}')
                    
                    # Descontar saldo y registrar transacción
                    cliente.cuenta.registrar_transaccion(
                        tipo='pago',
                        monto=pedido.total,
                        descripcion=f'Pago de Pedido #{pedido.id}',
                        pedido=pedido,
                        usuario=request.user
                    )
                    
                    messages.success(
                        request,
                        f'¡Pedido #{pedido.id} creado y pagado exitosamente! Nuevo saldo: ${cliente.cuenta.saldo_disponible:,.0f}'
                    )
                else:
                    messages.success(request, f'¡Pedido #{pedido.id} creado exitosamente!')
                
                return redirect('pedidos:detalle_pedido', pedido_id=pedido.id)
                
        except Plato.DoesNotExist:
            messages.error(request, 'Uno de los productos seleccionados no existe.')
        except ValueError as e:
            messages.error(request, str(e))
        except Exception as e:
            messages.error(request, f'Error al crear el pedido: {str(e)}')
            import traceback
            print(traceback.format_exc())  # Para debugging
        
        return redirect('pedidos:crear_pedido')
    
    # GET - Mostrar formulario
    try:
        from restaurante.models import Plato
        platos_disponibles = Plato.objects.filter(disponible_hoy=True)
    except:
        platos_disponibles = []
    
    context = {
        'cliente': cliente,
        'platos_disponibles': platos_disponibles,
    }
    return render(request, 'pedidos/nuevo_pedido.html', context)
@login_required
def catalogo_platos(request):
    """
    Vista del catálogo de platos disponibles
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.warning(request, 'Debes completar tu perfil antes de ver el catálogo.')
        return redirect('clientes:completar_perfil')
    
    # Obtener platos de la base de datos
    from restaurante.models import Plato
    
    platos = Plato.objects.filter(disponible_hoy=True)
    
    # Filtros
    busqueda = request.GET.get('busqueda', '')
    precio = request.GET.get('precio', '')
    
    if busqueda:
        platos = platos.filter(
            Q(nombre__icontains=busqueda) |  # ✅ Ahora reconoce Q
            Q(descripcion__icontains=busqueda)
        )
    
    if precio == 'bajo':
        platos = platos.filter(precio__lt=5000)
    elif precio == 'medio':
        platos = platos.filter(precio__gte=5000, precio__lte=15000)
    elif precio == 'alto':
        platos = platos.filter(precio__gt=15000)
    
    # Ordenar
    orden = request.GET.get('orden', '')
    if orden == 'precio-asc':
        platos = platos.order_by('precio')
    elif orden == 'precio-desc':
        platos = platos.order_by('-precio')
    elif orden == 'nombre':
        platos = platos.order_by('nombre')
    
    context = {
        'platos': platos,
        'cliente': cliente,
    }
    return render(request, 'pedidos/catalogo.html', context)


# ==================== VISTAS PARA ADMINISTRACIÓN/GESTIÓN ====================

@login_required
def lista_pedidos_admin(request):
    """
    Lista todos los pedidos en el sistema (ADMIN/SUPERVISOR)
    Panel de control para gestionar todos los pedidos
    """
    # Verificar si el usuario es admin/staff
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder.')
        return redirect('dashboard_cliente')
    
    # Filtros por defecto: pedidos pendientes o en curso
    pedidos = Pedido.objects.exclude(
        estado__in=['entregado', 'cancelado']
    ).order_by('-fecha_pedido')
    
    # Filtros
    estado_filtro = request.GET.get('estado')
    busqueda = request.GET.get('busqueda')

    if estado_filtro:
        pedidos = pedidos.filter(estado=estado_filtro)
        
    if busqueda:
        pedidos = pedidos.filter(
            Q(id__icontains=busqueda) | 
            Q(cliente__user__first_name__icontains=busqueda) |
            Q(cliente__user__last_name__icontains=busqueda)
        )
        
    context = {
        'pedidos': pedidos,
        'estados_choices': Pedido.ESTADOS_CHOICES,
    }
    return render(request, 'pedidos/admin/lista_pedidos.html', context)


@login_required
def detalle_pedido_admin(request, pedido_id):
    """
    Detalle completo de un pedido para GESTIÓN (ADMIN)
    Permite cambiar estado y asignar repartidor
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder.')
        return redirect('dashboard_cliente')
    
    pedido = get_object_or_404(Pedido, id=pedido_id)
    detalles = DetallePedido.objects.filter(pedido=pedido)

    context = {
        'pedido': pedido,
        'detalles': detalles,
        'estado_form': PedidoEstadoForm(instance=pedido), 
        'asignacion_form': AsignarRepartidorForm(instance=pedido),
    }
    return render(request, 'pedidos/admin/detalle_gestion.html', context)


@login_required
def actualizar_estado_pedido(request, pedido_id):
    """
    Actualiza el estado del pedido (ADMIN)
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('dashboard_cliente')
    
    pedido = get_object_or_404(Pedido, id=pedido_id)

    if request.method == 'POST':
        form = PedidoEstadoForm(request.POST, instance=pedido)
        if form.is_valid():
            form.save()
            messages.success(
                request, 
                f"Estado del Pedido #{pedido.id} actualizado a: {pedido.get_estado_display()}"
            )
            return redirect('detalle_pedido_admin', pedido_id=pedido.id)
        else:
            messages.error(request, "Error al actualizar el estado.")
            
    return redirect('detalle_pedido_admin', pedido_id=pedido.id)


@login_required
def asignar_repartidor(request, pedido_id):
    """
    Asigna un repartidor al pedido (ADMIN)
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('dashboard_cliente')
    
    pedido = get_object_or_404(Pedido, id=pedido_id)

    if request.method == 'POST':
        form = AsignarRepartidorForm(request.POST, instance=pedido)
        if form.is_valid():
            form.save()
            messages.success(request, f"Repartidor asignado al Pedido #{pedido.id}")
            return redirect('detalle_pedido_admin', pedido_id=pedido.id)
        else:
            messages.error(request, "Error al asignar repartidor.")
            
    return redirect('detalle_pedido_admin', pedido_id=pedido.id)


# ==================== VISTAS AJAX/API ====================

@login_required
def agregar_carrito(request, plato_id):
    """
    Agrega un plato al carrito (AJAX)
    """
    if request.method == 'POST':
        # Lógica para agregar al carrito
        # ... (agregar tu lógica aquí)
        return JsonResponse({'success': True, 'message': 'Plato agregado al carrito'})
    return JsonResponse({'success': False, 'message': 'Método no permitido'})





#__________________________________________________________________________________________________________________________________#
# pedidos/views.py - AGREGAR estas funciones

from django.http import JsonResponse
from django.views.decorators.http import require_POST
import json

# ====================================
# FUNCIONES DEL CARRITO
# ====================================

def obtener_carrito(request):
    """Obtiene el carrito de la sesión"""
    carrito = request.session.get('carrito', {})
    return carrito

def guardar_carrito(request, carrito):
    """Guarda el carrito en la sesión"""
    request.session['carrito'] = carrito
    request.session.modified = True

def calcular_totales_carrito(carrito):
    """Calcula subtotal, cantidad total de items"""
    cantidad_items = sum(item['cantidad'] for item in carrito.values())
    subtotal = sum(item['cantidad'] * item['precio'] for item in carrito.values())
    return {
        'cantidad_items': cantidad_items,
        'subtotal': subtotal
    }

@login_required
@require_POST
def agregar_al_carrito(request):
    """Agregar plato al carrito via AJAX"""
    try:
        data = json.loads(request.body)
        plato_id = data.get('plato_id')
        cantidad = int(data.get('cantidad', 1))
        
        plato = Plato.objects.get(id=plato_id, disponible=True)
        
        # Obtener carrito actual
        carrito = obtener_carrito(request)
        
        # Si el plato ya existe, sumar cantidad
        if str(plato_id) in carrito:
            carrito[str(plato_id)]['cantidad'] += cantidad
        else:
            # Agregar nuevo item
            carrito[str(plato_id)] = {
                'nombre': plato.nombre,
                'precio': float(plato.precio),
                'cantidad': cantidad,
                'imagen': plato.imagen.url if plato.imagen else None,
            }
        
        guardar_carrito(request, carrito)
        totales = calcular_totales_carrito(carrito)
        
        return JsonResponse({
            'success': True,
            'mensaje': f'{plato.nombre} agregado al carrito',
            'carrito': carrito,
            'cantidad_items': totales['cantidad_items'],
            'subtotal': totales['subtotal']
        })
        
    except Plato.DoesNotExist:
        return JsonResponse({'success': False, 'error': 'Plato no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_POST
def actualizar_cantidad_carrito(request):
    """Actualizar cantidad de un item en el carrito"""
    try:
        data = json.loads(request.body)
        plato_id = str(data.get('plato_id'))
        cantidad = int(data.get('cantidad'))
        
        carrito = obtener_carrito(request)
        
        if plato_id in carrito:
            if cantidad > 0:
                carrito[plato_id]['cantidad'] = cantidad
            else:
                del carrito[plato_id]  # Eliminar si cantidad es 0
            
            guardar_carrito(request, carrito)
            totales = calcular_totales_carrito(carrito)
            
            return JsonResponse({
                'success': True,
                'carrito': carrito,
                'cantidad_items': totales['cantidad_items'],
                'subtotal': totales['subtotal']
            })
        
        return JsonResponse({'success': False, 'error': 'Item no encontrado'}, status=404)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
@require_POST
def eliminar_del_carrito(request):
    """Eliminar item del carrito"""
    try:
        data = json.loads(request.body)
        plato_id = str(data.get('plato_id'))
        
        carrito = obtener_carrito(request)
        
        if plato_id in carrito:
            del carrito[plato_id]
            guardar_carrito(request, carrito)
            totales = calcular_totales_carrito(carrito)
            
            return JsonResponse({
                'success': True,
                'mensaje': 'Item eliminado',
                'carrito': carrito,
                'cantidad_items': totales['cantidad_items'],
                'subtotal': totales['subtotal']
            })
        
        return JsonResponse({'success': False, 'error': 'Item no encontrado'}, status=404)
        
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)

@login_required
def ver_carrito(request):
    """Vista del carrito completo"""
    carrito = obtener_carrito(request)
    totales = calcular_totales_carrito(carrito)
    
    context = {
        'carrito': carrito,
        'cantidad_items': totales['cantidad_items'],
        'subtotal': totales['subtotal'],
        'costo_envio': 2000,
        'total': totales['subtotal'] + 2000
    }
    
    return render(request, 'pedidos/carrito.html', context)

@login_required
def vaciar_carrito(request):
    """Vaciar todo el carrito"""
    request.session['carrito'] = {}
    request.session.modified = True
    messages.success(request, 'Carrito vaciado exitosamente')
    return redirect('pedidos:ver_carrito')

@login_required
def confirmar_pedido_desde_carrito(request):
    """Convertir carrito en pedido confirmado"""
    try:
        cliente = request.user.cliente_perfil
        carrito = obtener_carrito(request)
        
        if not carrito:
            messages.warning(request, 'El carrito está vacío')
            return redirect('pedidos:catalogo_platos')
        
        # Crear el pedido
        totales = calcular_totales_carrito(carrito)
        pedido = Pedido.objects.create(
            cliente=cliente,
            subtotal=totales['subtotal'],
            costo_envio=2000,
            total=totales['subtotal'] + 2000,
            estado='pendiente'
        )
        
        # Crear los detalles del pedido
        for plato_id, item in carrito.items():
            plato = Plato.objects.get(id=plato_id)
            DetallePedido.objects.create(
                pedido=pedido,
                plato=plato,
                cantidad=item['cantidad'],
                precio_unitario=item['precio'],
                subtotal=item['cantidad'] * item['precio']
            )
        
        # Vaciar carrito
        request.session['carrito'] = {}
        request.session.modified = True
        
        messages.success(request, f'¡Pedido #{pedido.id} creado exitosamente!')
        return redirect('pedidos:detalle_pedido', pedido_id=pedido.id)
        
    except Exception as e:
        messages.error(request, f'Error al crear el pedido: {str(e)}')
        return redirect('pedidos:ver_carrito')

    

@login_required
def cancelar_pedido(request, pedido_id):
    """
    Permite al cliente cancelar un pedido si está en estado permitido.
    """
    cliente = request.user.cliente_perfil
    pedido = get_object_or_404(Pedido, id=pedido_id, cliente=cliente)
    
    # Verificar que el pedido se puede cancelar
    if pedido.estado not in ['pendiente', 'confirmado']:
        messages.error(
            request,
            f'❌ No puedes cancelar este pedido porque está en estado: {pedido.get_estado_display()}'
        )
        return redirect('pedidos:detalle_pedido', pedido_id=pedido_id)
    
    if request.method == 'POST':
        motivo = request.POST.get('motivo', 'Cancelado por el cliente')
        
        # Cancelar el pedido
        pedido.estado = 'cancelado'
        
        # ✅ Actualizar observaciones en lugar de notas
        if pedido.observaciones:
            pedido.observaciones += f"\n\n[CANCELADO] {motivo}"
        else:
            pedido.observaciones = f"[CANCELADO] {motivo}"
        
        pedido.save()
        
        messages.success(
            request,
            f'✓ Pedido #{pedido.id} cancelado exitosamente.'
        )
        return redirect('pedidos:mis_pedidos')
    
    context = {
        'pedido': pedido
    }
    return render(request, 'pedidos/cancelar_pedido.html', context)
        
    

    