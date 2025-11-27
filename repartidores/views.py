from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

# Importamos modelos y formularios de las aplicaciones necesarias
from .models import Repartidor # Para el perfil del repartidor
from pedidos.models import Pedido # Para consultar los pedidos (F.8)
from .forms import EstadoOperativoForm, PedidoEntregaForm # Formularios de esta app


# ----------------------------------------------------------------------
# 1. PANEL PRINCIPAL Y ESTADO OPERATIVO (F.8)
# ----------------------------------------------------------------------

@login_required
# @role_required('repartidor') # Asumimos validación de rol
def panel_repartidor(request):
    """
    Dashboard principal del repartidor. Muestra el estado operativo actual 
    y la lista de pedidos pendientes/asignados.
    """
    try:
        repartidor = request.user.repartidor_perfil
    except Repartidor.DoesNotExist:
        messages.error(request, "Perfil de repartidor no encontrado.")
        return redirect('clientes:login_cliente')

    # Pedidos asignados al repartidor que están en ruta o pendientes de recoger
    pedidos_pendientes = Pedido.objects.filter(
        repartidor=repartidor,
        estado__in=['en_preparacion', 'en_ruta'] 
    ).order_by('fecha_entrega_programada')

    context = {
        'repartidor': repartidor,
        'estado_form': EstadoOperativoForm(instance=repartidor),
        'pedidos_pendientes': pedidos_pendientes,
    }
    return render(request, 'repartidores/panel_repartidor.html', context)


@login_required
# @role_required('repartidor')
def actualizar_estado_operativo(request):
    """
    Permite al repartidor cambiar su estado (disponible, en descanso, etc.).
    """
    repartidor = get_object_or_404(Repartidor, user=request.user)
    
    if request.method == 'POST':
        form = EstadoOperativoForm(request.POST, instance=repartidor)
        if form.is_valid():
            form.save()
            messages.success(request, f"Tu estado ha sido actualizado a: {repartidor.get_estado_operativo_display()}.")
        else:
            messages.error(request, "Error al actualizar el estado.")
            
    return redirect('repartidores:panel_repartidor')


# ----------------------------------------------------------------------
# 2. GESTIÓN DE PEDIDOS ASIGNADOS (F.8)
# ----------------------------------------------------------------------

@login_required
# @role_required('repartidor')
def detalle_pedido_repartidor(request, pedido_id):
    """
    Muestra el detalle del pedido, la ruta de entrega y el formulario para marcar la entrega (F.8).
    """
    # Aseguramos que el pedido esté asignado a este repartidor y no esté entregado/cancelado
    pedido = get_object_or_404(
        Pedido, 
        id=pedido_id, 
        repartidor__user=request.user, 
        estado__in=['en_preparacion', 'en_ruta']
    )
    
    # Asumimos que la dirección de entrega es la dirección principal del cliente
    direccion_destino = pedido.cliente.direccion
    
    # Formulario para registrar la entrega y pago (F.8)
    entrega_form = PedidoEntregaForm(instance=pedido)
    
    context = {
        'pedido': pedido,
        'direccion_destino': direccion_destino,
        'entrega_form': entrega_form,
        # Opcional: Integrar aquí un servicio de mapas/rutas 
    }
    return render(request, 'repartidores/detalle_pedido.html', context)


@login_required
# @role_required('repartidor')
def confirmar_entrega_pago(request, pedido_id):
    """
    Procesa el formulario POST cuando el repartidor marca el pedido como Entregado, 
    registrando el pago recibido (F.8) y actualizando el estado (F.6).
    """
    pedido = get_object_or_404(
        Pedido, 
        id=pedido_id, 
        repartidor__user=request.user
    )

    if request.method == 'POST':
        form = PedidoEntregaForm(request.POST, instance=pedido)
        if form.is_valid():
            # Actualiza el estado a 'entregado' y registra el pago (asume que el form tiene campos de pago)
            pedido.estado = 'entregado'
            # Aquí iría la lógica de registro de pago (por ejemplo, si recibió efectivo)
            pedido.save() 
            
            # Opcional: Actualizar el estado del repartidor si era su último pedido
            # request.user.repartidor_perfil.estado_operativo = 'disponible'
            # request.user.repartidor_perfil.save()
            
            messages.success(request, f"Pedido #{pedido.id} marcado como Entregado y pago recibido.")
            return redirect('repartidores:panel_repartidor')
        else:
            messages.error(request, "Error al confirmar la entrega. Revisa el formulario.")
    
    return redirect('repartidores:detalle_pedido_repartidor', pedido_id=pedido.id)


# ----------------------------------------------------------------------
# 3. LISTADO DE PEDIDOS COMPLETADOS (F.10 - Historial)
# ----------------------------------------------------------------------

@login_required
# @role_required('repartidor')
def historial_entregas(request):
    """
    Muestra el historial de pedidos entregados por el repartidor.
    """
    repartidor = get_object_or_404(Repartidor, user=request.user)
    
    pedidos_completados = Pedido.objects.filter(
        repartidor=repartidor,
        estado='entregado'
    ).order_by('-fecha_entrega_programada')
    
    context = {
        'historial': pedidos_completados,
    }
    return render(request, 'repartidores/historial_entregas.html', context)

@login_required
def rutas_diarias_view(request):
    return render(request, 'repartidores/rutas_diarias.html')

@login_required
def rutas_semanales_view(request):
    return render(request, 'repartidores/rutas_semanales.html')

@login_required
def mapa_entregas_view(request):
    return render(request, 'repartidores/mapa_entregas.html')