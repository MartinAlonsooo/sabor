from django.urls import path
from . import views

app_name = 'repartidores'

urlpatterns = [
    # 🔹 Dashboard principal del repartidor
    path('dashboard/', views.panel_repartidor, name='panel_repartidor'),

    # 🔹 Estado operativo
    path('estado/actualizar/', views.actualizar_estado_operativo, name='actualizar_estado_operativo'),

    # 🔹 Gestión de pedidos asignados
    path('pedido/<int:pedido_id>/', views.detalle_pedido_repartidor, name='detalle_pedido_repartidor'),
    path('pedido/<int:pedido_id>/confirmar-entrega/', views.confirmar_entrega_pago, name='confirmar_entrega_pago'),

    # 🔹 Historial de entregas
    path('historial/', views.historial_entregas, name='historial_entregas'),

    # 🔹 Rutas y mapa de entregas
    path('rutas/diarias/', views.rutas_diarias_view, name='rutas_diarias'),
    path('rutas/semanales/', views.rutas_semanales_view, name='rutas_semanales'),
    path('mapa/', views.mapa_entregas_view, name='mapa_entregas'),
]
