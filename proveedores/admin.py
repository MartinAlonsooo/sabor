from django.contrib import admin
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string
from django.db import transaction
from django.contrib import messages as django_messages
from .models import Proveedor, ProveedorRegistro, TipoProveedor
import logging

logger = logging.getLogger(__name__)


@admin.register(TipoProveedor)
class TipoProveedorAdmin(admin.ModelAdmin):
    list_display = ['nombre', 'descripcion']
    search_fields = ['nombre']


@admin.register(Proveedor)
class ProveedorAdmin(admin.ModelAdmin):
    list_display = ['nombre_empresa', 'rut_empresa', 'email_contacto', 'tipo', 'activo', 'user', 'fecha_registro']
    list_filter = ['activo', 'tipo', 'fecha_registro']
    search_fields = ['nombre_empresa', 'rut_empresa', 'email_contacto']
    readonly_fields = ['fecha_registro']
    
    # Mostrar si tiene usuario o no
    def user(self, obj):
        if obj.user:
            return f"✅ {obj.user.username}"
        return "❌ Sin usuario"
    user.short_description = "Usuario"


@admin.register(ProveedorRegistro)
class ProveedorRegistroAdmin(admin.ModelAdmin):
    list_display = ['nombre_empresa', 'rut_empresa', 'email_contacto', 'tipo', 'estado_visual', 'fecha_solicitud']
    list_filter = ['aprobado', 'tipo', 'fecha_solicitud']
    search_fields = ['nombre_empresa', 'rut_empresa', 'email_contacto']
    readonly_fields = ['fecha_solicitud']
    
    actions = ['aprobar_y_crear_proveedor']
    
    def estado_visual(self, obj):
        """Muestra el estado de aprobación de forma visual"""
        if obj.aprobado:
            # Verificar si también existe en Proveedor
            existe_proveedor = Proveedor.objects.filter(
                rut_empresa=obj.rut_empresa,
                email_contacto=obj.email_contacto
            ).exists()
            
            if existe_proveedor:
                return "✅ Aprobado y Activo"
            else:
                return "⚠️ Aprobado pero incompleto"
        return "⏳ Pendiente"
    estado_visual.short_description = "Estado"
    
    @admin.action(description='✅ Aprobar y crear proveedor con usuario')
    def aprobar_y_crear_proveedor(self, request, queryset):
        """
        Admin action para aprobar solicitudes y crear proveedores automáticamente.
        """
        aprobados = 0
        errores = 0
        
        for registro in queryset:
            try:
                with transaction.atomic():
                    # 1. Verificar que no exista ya un proveedor con ese RUT
                    if Proveedor.objects.filter(rut_empresa=registro.rut_empresa).exists():
                        django_messages.warning(
                            request, 
                            f"❌ {registro.nombre_empresa}: Ya existe un Proveedor con el RUT {registro.rut_empresa}"
                        )
                        errores += 1
                        continue
                    
                    # 2. Verificar que tenga un tipo asignado
                    if not registro.tipo:
                        django_messages.warning(
                            request,
                            f"❌ {registro.nombre_empresa}: Debe asignar un Tipo de Proveedor antes de aprobar."
                        )
                        errores += 1
                        continue
                    
                    # 3. Generar nombre de usuario único y seguro
                    rut_limpio = registro.rut_empresa.replace('.', '').replace('-', '').replace(' ', '')
                    username_base = f"prov_{rut_limpio}"
                    username = username_base
                    
                    # Asegurar que el username sea único
                    counter = 1
                    while User.objects.filter(username=username).exists():
                        username = f"{username_base}_{counter}"
                        counter += 1
                    
                    # 4. Generar contraseña temporal segura (12 caracteres)
                    password_temporal = get_random_string(12)
                    
                    # 5. Crear el usuario de Django
                    user_instance = User.objects.create_user(
                        username=username,
                        email=registro.email_contacto,
                        password=password_temporal,
                        first_name=registro.contacto_principal[:30],
                    )
                    
                    logger.info(f"Usuario creado: {username}")
                    
                    # 6. Crear el Proveedor activo
                    proveedor_nuevo = Proveedor.objects.create(
                        user=user_instance,
                        nombre_empresa=registro.nombre_empresa,
                        rut_empresa=registro.rut_empresa,
                        contacto_principal=registro.contacto_principal,
                        email_contacto=registro.email_contacto,
                        telefono=registro.telefono,
                        direccion=registro.direccion,
                        tipo=registro.tipo,
                        activo=True
                    )
                    
                    logger.info(f"Proveedor creado: {proveedor_nuevo.nombre_empresa}")
                    
                    # 7. Marcar la solicitud como aprobada
                    registro.aprobado = True
                    registro.save()
                    
                    # 8. Mensaje de éxito con la contraseña
                    django_messages.success(
                        request,
                        f"✅ {registro.nombre_empresa} aprobado exitosamente.\n"
                        f"📧 Email: {registro.email_contacto}\n"
                        f"👤 Usuario: {username}\n"
                        f"🔑 Contraseña temporal: {password_temporal}\n"
                        f"⚠️ IMPORTANTE: Envía estos datos al proveedor por email seguro."
                    )
                    
                    aprobados += 1
                    
            except Exception as e:
                logger.error(f"Error al aprobar {registro.nombre_empresa}: {e}", exc_info=True)
                django_messages.error(
                    request,
                    f"❌ Error al procesar {registro.nombre_empresa}: {str(e)}"
                )
                errores += 1
        
        # Mensaje resumen
        if aprobados > 0:
            django_messages.success(request, f"✅ Total: {aprobados} proveedor(es) aprobado(s).")
        if errores > 0:
            django_messages.warning(request, f"⚠️ Total: {errores} solicitud(es) con errores.")