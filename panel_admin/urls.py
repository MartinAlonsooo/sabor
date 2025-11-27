from django.urls import path
from . import views

app_name = "panel_admin"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("proveedores/", views.lista_solicitudes_proveedor, name="lista_solicitudes_proveedor"),
    path("proveedores/<int:registro_id>/aprobar/", views.aprobar_solicitud_proveedor, name="aprobar_solicitud_proveedor"),
]
