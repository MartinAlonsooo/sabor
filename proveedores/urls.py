# ============================================
# proveedores/urls.py
# ============================================
from django.urls import path
from . import views

app_name = 'proveedores'

urlpatterns = [
    path('', views.lista_proveedores, name='lista_proveedores'),
    path('agregar/', views.agregar_proveedor_view, name='agregar_proveedor'),
    path('perfil/editar/<int:pk>/', views.editar_proveedor_view_simple, name='editar_proveedor'),
    path('ofertas/', views.ofertas_proveedor_view, name='ofertas_proveedor'),

#LOGEO PROVEEDOR    
    path('login/', views.proveedor_login, name='login_proveedor'),
    path('logout/', views.proveedor_logout, name='logout_proveedor'),
    path('dashboard/', views.proveedor_dashboard, name='dashboard_proveedor'),
    path('registro/', views.registro_proveedor, name='registro_proveedor'),
    ]