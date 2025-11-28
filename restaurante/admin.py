# restaurante/admin.py

from django.contrib import admin
from .models import Categoria, Plato
from clientes.models import MenuSemanal, MenuSemanalDetalle

@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'descripcion']
    search_fields = ['nombre']

@admin.register(Plato)
class PlatoAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'categoria', 'precio', 'stock_disponible', 'disponible_hoy']
    list_filter = ['disponible_hoy', 'categoria']
    search_fields = ['nombre', 'descripcion']
    
    # ❌ SI TIENES ESTAS LÍNEAS, ELIMÍNALAS:
    # list_select_related = ['proveedor']
    # raw_id_fields = ['proveedor']
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('nombre', 'categoria', 'descripcion', 'imagen')
        }),
        ('Precio y Stock', {
            'fields': ('precio', 'stock_disponible', 'disponible_hoy')
        }),
    )


#__________________________________________________________________________________________________________#

