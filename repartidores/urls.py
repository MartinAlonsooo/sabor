# ============================================
# repartidores/urls.py
# ============================================
from django.urls import path
from . import views

app_name = 'repartidores'

urlpatterns = [
    path('rutas-diarias/', views.rutas_diarias_view, name='rutas_diarias'),
    path('rutas-semanales/', views.rutas_semanales_view, name='rutas_semanales'),
    path('mapa-entregas/', views.mapa_entregas_view, name='mapa_entregas'),
]
