# ============================================
# clientes/urls.py
# ============================================
from django.urls import path
from . import views

app_name = 'clientes'

urlpatterns = [
    # Autenticación
    path('', views.home_view, name='home_cliente'),
    path('login/', views.login_view, name='login_cliente'),
    path('logout/', views.logout_view, name='logout_cliente'),
    path('registro/', views.registro_cliente, name='registro_cliente'),
    path('dashboard/', views.dashboard_cliente, name='dashboard_cliente'),
    path('password-reset/', views.password_reset_view, name='password_reset'),
    
    # Perfil y cuenta
    path('perfil/', views.perfil_view, name='perfil_cliente'),
    path('cuenta/', views.cuenta_view, name='cuenta_cliente'),
    path('perfil/completar/', views.completar_perfil, name='completar_perfil'),

    
    # Menú semanal
    path('menu-semanal/', views.menu_semanal_view, name='menu_semanal_cliente'),
    
    # Administración (solo staff)
    path('recargar-saldo/<int:cliente_id>/', views.recargar_saldo_view, name='recargar_saldo'),
]