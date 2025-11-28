# clientes/admin.py

from django.contrib import admin
from .models import Cliente, Cuenta, MenuSemanal, Transaccion, SuscripcionMenu, MenuSemanalDetalle

# ==================== CLIENTE ====================
@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['get_user_full_name', 'rut', 'telefono', 'direccion']
    search_fields = ['user__username', 'user__email', 'user__first_name', 'user__last_name', 'rut']
    
    def get_user_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username
    get_user_full_name.short_description = 'Usuario'
    
    fieldsets = (
        ('Usuario', {
            'fields': ('user',)
        }),
        ('Información Personal', {
            'fields': ('rut', 'telefono', 'direccion')
        }),
        ('Cuenta', {
            'fields': ('cuenta',),
            'classes': ('collapse',)
        }),
    )


# ==================== CUENTA ====================
@admin.register(Cuenta)
class CuentaAdmin(admin.ModelAdmin):
    list_display = ['id', 'get_cliente', 'saldo_disponible', 'fecha_creacion', 'fecha_actualizacion']
    search_fields = ['cliente__user__username', 'cliente__rut']
    list_filter = ['fecha_creacion']
    readonly_fields = ['fecha_creacion', 'fecha_actualizacion']
    
    def get_cliente(self, obj):
        try:
            return obj.cliente.user.get_full_name() or obj.cliente.user.username
        except:
            return "Sin cliente"
    get_cliente.short_description = 'Cliente'


# ==================== TRANSACCION ====================
@admin.register(Transaccion)
class TransaccionAdmin(admin.ModelAdmin):
    list_display = ['id', 'get_cuenta_cliente', 'tipo', 'monto', 'saldo_nuevo', 'fecha']
    list_filter = ['tipo', 'fecha']
    search_fields = ['cuenta__cliente__user__username', 'descripcion']
    readonly_fields = ['fecha']
    date_hierarchy = 'fecha'
    
    def get_cuenta_cliente(self, obj):
        try:
            return obj.cuenta.cliente.user.get_full_name()
        except:
            return "N/A"
    get_cuenta_cliente.short_description = 'Cliente'


# ==================== MENÚ SEMANAL ====================
class MenuSemanalDetalleInline(admin.TabularInline):
    model = MenuSemanalDetalle
    extra = 1
    fields = ['plato', 'dia_semana', 'orden']
    autocomplete_fields = ['plato']


@admin.register(MenuSemanal)
class MenuSemanalAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'fecha_inicio', 'fecha_fin', 'precio_total', 'activo', 'get_creado_por', 'fecha_actualizacion']
    list_filter = ['activo', 'fecha_inicio', 'fecha_fin']
    search_fields = ['nombre', 'descripcion']
    readonly_fields = ['fecha_creacion', 'fecha_actualizacion']
    inlines = [MenuSemanalDetalleInline]
    date_hierarchy = 'fecha_inicio'
    
    def get_creado_por(self, obj):
        if obj.creado_por:
            return obj.creado_por.username
        return "N/A"
    get_creado_por.short_description = 'Creado Por'
    
    fieldsets = (
        ('Información Básica', {
            'fields': ('nombre', 'descripcion', 'imagen')
        }),
        ('Vigencia', {
            'fields': ('fecha_inicio', 'fecha_fin', 'activo')
        }),
        ('Precio', {
            'fields': ('precio_total',)
        }),
        ('Metadatos', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # Si es creación
            obj.creado_por = request.user
        super().save_model(request, obj, form, change)


# ==================== DETALLE MENÚ SEMANAL ====================
@admin.register(MenuSemanalDetalle)
class MenuSemanalDetalleAdmin(admin.ModelAdmin):
    list_display = ['get_menu_nombre', 'plato', 'dia_semana', 'orden']
    list_filter = ['dia_semana', 'menu']
    search_fields = ['menu__nombre', 'plato__nombre']
    autocomplete_fields = ['plato']
    
    def get_menu_nombre(self, obj):
        return obj.menu.nombre
    get_menu_nombre.short_description = 'Menú'


# ==================== SUSCRIPCIÓN MENÚ ====================
@admin.register(SuscripcionMenu)
class SuscripcionMenuAdmin(admin.ModelAdmin):
    list_display = ['get_cliente', 'get_menu', 'get_pedido', 'fecha_suscripcion', 'activo']
    list_filter = ['activo', 'fecha_suscripcion']
    search_fields = ['cliente__user__username', 'menu__nombre']
    readonly_fields = ['fecha_suscripcion']
    date_hierarchy = 'fecha_suscripcion'
    
    def get_cliente(self, obj):
        return obj.cliente.user.get_full_name() or obj.cliente.user.username
    get_cliente.short_description = 'Cliente'
    
    def get_menu(self, obj):
        return obj.menu.nombre
    get_menu.short_description = 'Menú'
    
    def get_pedido(self, obj):
        if obj.pedido:
            return f"Pedido #{obj.pedido.id}"
        return "Sin pedido"
    get_pedido.short_description = 'Pedido'