# ============================================
# restaurante/urls.py
# ============================================
from django.urls import path
from . import views

app_name = 'restaurante'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('platos/catalogo/', views.catalogo_platos, name='catalogo_platos'),
    path('platos/', views.gestion_platos_view, name='gestion_platos'),
    path('platos/agregar/', views.agregar_plato_view, name='agregar_plato'),
    path('platos/editar/<int:plato_id>/', views.editar_plato_view, name='editar_plato'),
    path('platos/eliminar/<int:plato_id>/', views.eliminar_plato_view, name='eliminar_plato'),
]