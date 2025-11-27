from django.urls import path
from . import views

app_name = 'pedidos'

urlpatterns = [
    # ==================== RUTAS PARA CLIENTES ====================
    # Catálogo y pedidos
    path('catalogo/', views.catalogo_platos, name='catalogo_platos'),
    path('mis-pedidos/', views.mis_pedidos, name='mis_pedidos'),
    path('crear/', views.crear_pedido, name='crear_pedido'),
    
    # Detalle y seguimiento (CLIENTE)
    path('<int:pedido_id>/', views.detalle_pedido, name='detalle_pedido'),
    path('<int:pedido_id>/seguimiento/', views.seguimiento_pedido, name='seguimiento_pedido'),
    
    # AJAX
    path('carrito/agregar/<int:plato_id>/', views.agregar_carrito, name='agregar_carrito'),
    
    # ==================== RUTAS PARA ADMINISTRACIÓN ====================
    # Gestión de pedidos (ADMIN/STAFF)
    path('admin/lista/', views.lista_pedidos_admin, name='lista_pedidos_admin'),
    path('admin/<int:pedido_id>/', views.detalle_pedido_admin, name='detalle_pedido_admin'),
    path('admin/<int:pedido_id>/actualizar-estado/', views.actualizar_estado_pedido, name='actualizar_estado'),
    path('admin/<int:pedido_id>/asignar-repartidor/', views.asignar_repartidor, name='asignar_repartidor'),
]