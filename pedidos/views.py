# pedidos/views.py - ORGANIZADO Y LIMPIO
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.core.exceptions import ObjectDoesNotExist

from .models import Pedido, DetallePedido
from clientes.models import Cliente
from .forms import PedidoEstadoForm, AsignarRepartidorForm


# ==================== VISTAS PARA CLIENTES ====================


@login_required
def mis_pedidos(request):
    """
    Lista de pedidos del cliente autenticado.

    1. Verifica si el usuario logueado tiene un perfil de Cliente (cliente_perfil).
    2. Si no tiene perfil, lo redirige a la vista de completar_perfil.
    3. Si tiene perfil, carga y filtra sus pedidos.
    """
    try:
        cliente = request.user.cliente_perfil
        pedidos = Pedido.objects.filter(cliente=cliente).order_by('-fecha_pedido')
        
        
        estado = request.GET.get('estado')
        if estado:
             pedidos = pedidos.filter(estado=estado)
        
        context = {
            'pedidos': pedidos,
            # Se requiere que ESTADOS_CHOICES esté definido en su modelo Pedido
            'estados_choices': Pedido.ESTADOS_CHOICES, 
        }
        return render(request, 'pedidos/mis_pedidos.html', context)
        
    except ObjectDoesNotExist:
        messages.warning(request, '¡Bienvenido! Antes de hacer pedidos, necesitamos que completes tu información de cliente y dirección.')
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
        return redirect('mis_pedidos')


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
        
        if request.method == 'POST':
            # Lógica para procesar el pedido
            # ... (agregar tu lógica aquí)
            messages.success(request, 'Pedido creado exitosamente.')
            return redirect('mis_pedidos')
        
        context = {
            'cliente': cliente,
        }
        return render(request, 'pedidos/nuevo_pedido.html', context)
    except:
        messages.error(request, 'Debes completar tu perfil de cliente.')
        return redirect('registro_cliente')


@login_required
def catalogo_platos(request):
    """
    Catálogo de platos disponibles para pedir
    """
    # from comilones.models import Plato  # Importar cuando esté disponible
    
    context = {
        'platos': [],  # Agregar tus platos aquí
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