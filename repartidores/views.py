from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from sabor.roles import role_required
from .models import Repartidor
from pedidos.models import Pedido
from .forms import EstadoOperativoForm, PedidoEntregaForm


# ----------------------------------------------------------------------
# 1. PANEL PRINCIPAL Y ESTADO OPERATIVO (F.8)
# ----------------------------------------------------------------------

@login_required
@role_required('repartidor')
def panel_repartidor(request):
    """
    Dashboard principal del repartidor.
    Muestra el estado operativo actual y los pedidos pendientes/asignados.
    """
    try:
        repartidor = request.user.repartidor_perfil
    except Repartidor.DoesNotExist:
        messages.error(request, "Perfil de repartidor no encontrado.")
        return redirect('clientes:login_cliente')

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
@role_required('repartidor')
def actualizar_estado_operativo(request):
    """
    Permite al repartidor cambiar su estado (disponible, en descanso, etc.).
    """
    repartidor = get_object_or_404(Repartidor, user=request.user)

    if request.method == 'POST':
        form = EstadoOperativoForm(request.POST, instance=repartidor)
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f"Tu estado ha sido actualizado a: {repartidor.get_estado_operativo_display()}."
            )
        else:
            messages.error(request, "Error al actualizar el estado.")

    return redirect('repartidores:panel_repartidor')


# ----------------------------------------------------------------------
# 2. GESTIÓN DE PEDIDOS ASIGNADOS (F.8)
# ----------------------------------------------------------------------

@login_required
@role_required('repartidor')
def detalle_pedido_repartidor(request, pedido_id):
    """
    Muestra el detalle del pedido, la ruta de entrega y 
    el formulario para marcar la entrega.
    """
    pedido = get_object_or_404(
        Pedido,
        id=pedido_id,
        repartidor__user=request.user,
        estado__in=['en_preparacion', 'en_ruta']
    )

    direccion_destino = pedido.cliente.direccion
    entrega_form = PedidoEntregaForm(instance=pedido)

    context = {
        'pedido': pedido,
        'direccion_destino': direccion_destino,
        'entrega_form': entrega_form,
    }
    return render(request, 'repartidores/detalle_pedido.html', context)


@login_required
@role_required('repartidor')
def confirmar_entrega_pago(request, pedido_id):
    """
    Procesa el formulario cuando el repartidor marca
    el pedido como entregado y registra el pago.
    """
    pedido = get_object_or_404(
        Pedido,
        id=pedido_id,
        repartidor__user=request.user
    )

    if request.method == 'POST':
        form = PedidoEntregaForm(request.POST, instance=pedido)
        if form.is_valid():
            # Cambiar estado del pedido
            pedido.estado = 'entregado'
            # Si tu form tiene campos de pago, puedes procesarlos aquí.
            pedido.save()

            # Podrías actualizar el estado del repartidor si no tiene más pedidos
            # if not Pedido.objects.filter(repartidor=pedido.repartidor, estado__in=['en_preparacion','en_ruta']).exists():
            #     pedido.repartidor.estado_operativo = 'disponible'
            #     pedido.repartidor.save()

            messages.success(
                request,
                f"Pedido #{pedido.id} marcado como entregado y pago registrado."
            )
            return redirect('repartidores:panel_repartidor')
        else:
            messages.error(request, "Error al confirmar la entrega. Revisa el formulario.")
            return redirect('repartidores:detalle_pedido_repartidor', pedido_id=pedido.id)

    return redirect('repartidores:panel_repartidor')


# ----------------------------------------------------------------------
# 3. HISTORIAL DE ENTREGAS (F.10)
# ----------------------------------------------------------------------

@login_required
@role_required('repartidor')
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


# ----------------------------------------------------------------------
# 4. VISTAS DE APOYO (RUTAS Y MAPA)
# ----------------------------------------------------------------------

@login_required
@role_required('repartidor')
def rutas_diarias_view(request):
    """
    Vista para mostrar rutas diarias del repartidor.
    """
    return render(request, 'repartidores/rutas_diarias.html')


@login_required
@role_required('repartidor')
def rutas_semanales_view(request):
    """
    Vista para mostrar rutas semanales del repartidor.
    """
    return render(request, 'repartidores/rutas_semanales.html')


@login_required
@role_required('repartidor')
def mapa_entregas_view(request):
    """
    Vista para mostrar un mapa de entregas del repartidor.
    """
    return render(request, 'repartidores/mapa_entregas.html')
