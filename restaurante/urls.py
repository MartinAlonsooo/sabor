# restaurante/urls.py

from django.urls import path
from . import views

app_name = 'restaurante'

urlpatterns = [
    # ==================== RUTAS PÚBLICAS (CLIENTES) ====================
    path('catalogo/', views.catalogo_platos, name='catalogo_platos'),
    path('plato/<int:plato_id>/', views.detalle_plato, name='detalle_plato'),
    
    # ==================== RUTAS DE ADMINISTRACIÓN ====================
    # Gestión de Platos
    path('admin/platos/', views.lista_platos_admin, name='lista_platos_admin'),
    path('admin/platos/crear/', views.crear_editar_plato, name='crear_plato'),
    path('admin/platos/editar/<int:plato_id>/', views.crear_editar_plato, name='editar_plato'),
    path('admin/platos/eliminar/<int:plato_id>/', views.eliminar_plato, name='eliminar_plato'),
    path('admin/platos/eliminar/<int:plato_id>/', views.eliminar_plato, name='eliminar_plato'),
    
    # Gestión de Categorías
    path('admin/categorias/', views.lista_categorias_admin, name='lista_categorias_admin'),
    path('admin/categorias/eliminar/', views.eliminar_categoria, name='eliminar_categoria'),
    path('admin/categorias/crear/', views.crear_editar_categoria, name='crear_categoria'),
    path('admin/categorias/editar/<int:categoria_id>/', views.crear_editar_categoria, name='editar_categoria'),
    
    # Dashboard
    path('admin/dashboard/', views.dashboard_view, name='dashboard_admin'),


    #==============================================APARTES=============================================================#

    
    path('admin/menus/', views.lista_menus_admin, name='lista_menus_admin'),
    path('admin/menus/crear/', views.crear_menu_admin, name='crear_menu_admin'),
    path('admin/menus/editar/<int:menu_id>/', views.editar_menu_admin, name='editar_menu_admin'),
    path('admin/menus/eliminar/<int:menu_id>/', views.eliminar_menu_admin, name='eliminar_menu_admin'),
    path('admin/menus/<int:menu_id>/agregar-plato/', views.agregar_plato_menu, name='agregar_plato_menu'),
    path('admin/menus/detalle/eliminar/<int:detalle_id>/', views.eliminar_plato_menu, name='eliminar_plato_menu'),

    
    # ========================================
    # URLs de Categorías (Administración)
    # ========================================
    
    # Editar categoría existente

    
    # Activar/Desactivar categoría
    path('admin/categorias/toggle/<int:categoria_id>/', 
         views.toggle_categoria_activa, 
         name='toggle_categoria_activa'),
    
    # Ver detalle de categoría
    path('admin/categorias/detalle/<int:categoria_id>/', 
         views.detalle_categoria, 
         name='detalle_categoria'),
    
    # Reordenar categorías (opcional)
    path('admin/categorias/reordenar/', 
         views.reordenar_categorias, 
         name='reordenar_categorias'),
    
    # AJAX: Verificar nombre único (opcional)
    path('admin/categorias/verificar-nombre/', 
         views.verificar_nombre_categoria, 
         name='verificar_nombre_categoria'),
]