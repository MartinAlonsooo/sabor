
from django.urls import path
from . import views

app_name = 'clientes'  # Importante: define el namespace

urlpatterns = [
    path('', views.home_view, name='home_cliente'),
    path('registro/', views.registro_cliente, name='registro_cliente'),
    path('login/', views.login_view, name='login_cliente'),
    path('logout/', views.logout_view, name='logout_cliente'),
    path('perfil/', views.perfil_view, name='perfil_cliente'),
    path('cuenta/', views.cuenta_view, name='cuenta_cliente'),
    path('menu-semanal/', views.menu_semanal_view, name='menu_semanal_cliente'),
    path('dashboard/', views.dashboard_cliente, name='dashboard_cliente'),  
    path('completar-perfil/', views.completar_perfil, name='completar_perfil'),
    path('recargar-saldo/<int:cliente_id>/', views.recargar_saldo_view, name='recargar_saldo'),


    path('menus/', views.ver_menus_disponibles, name='ver_menus_disponibles'),
    path('menus/<int:menu_id>/', views.detalle_menu, name='detalle_menu'),
    path('menus/<int:menu_id>/tomar/', views.tomar_menu, name='tomar_menu'),
]
