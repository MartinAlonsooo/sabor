from django.urls import path
from . import views

app_name = 'proveedores'

urlpatterns = [
    # 🔹 Autenticación proveedor
    path('login/', views.proveedor_login, name='login_proveedor'),
    path('logout/', views.proveedor_logout, name='logout_proveedor'),

    # 🔹 Dashboard y paneles del proveedor (ROL: proveedor)
    path('dashboard/', views.proveedor_dashboard, name='dashboard_proveedor'),
    path('oferta/', views.panel_oferta_proveedor, name='panel_oferta_proveedor'),
    path('perfil/editar/<int:pk>/', views.editar_proveedor_view_simple, name='editar_proveedor'),
    path('ofertas/', views.ofertas_proveedor_view, name='ofertas_proveedor'),

    # 🔹 Registro de nuevos proveedores (solicitud pública)
    path('registro/', views.registro_proveedor, name='registro_proveedor'),

    # 🔹 Gestión administrativa (ROL: administrador)
    path('admin/lista/', views.lista_proveedores, name='lista_proveedores'),
    path('admin/nuevo/', views.crear_editar_proveedor, name='crear_proveedor'),
    path('admin/editar/<int:proveedor_id>/', views.crear_editar_proveedor, name='editar_proveedor_admin'),
    path('admin/agregar/', views.agregar_proveedor_view, name='agregar_proveedor_view'),
]
