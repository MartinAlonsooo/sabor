from django.db import models
from django.conf import settings
from django.utils import timezone 
from django.contrib.auth.models import User

# ... (Clase TipoProveedor sin cambios) ...
class TipoProveedor(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, null=True)
    
    class Meta:
        verbose_name_plural = "Tipos de Proveedor"
    
    def __str__(self):
        return self.nombre

# ----------------------------------------------------------------------
# CORRECCIÓN: Agregar related_name='proveedor_perfil'
# ----------------------------------------------------------------------


class Proveedor(models.Model):

    # Esta es la única definición del campo de usuario
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        # El acceso desde request.user es ahora 'proveedor_perfil'
        related_name='proveedor_perfil' 
    ) 
    
    nombre_empresa = models.CharField(max_length=255)
    rut_empresa = models.CharField(max_length=50, unique=True)
    contacto_principal = models.CharField(max_length=255)
    email_contacto = models.EmailField(unique=True)
    telefono = models.CharField(max_length=50)
    direccion = models.CharField(max_length=255)
    tipo = models.ForeignKey(TipoProveedor, on_delete=models.SET_NULL, null=True, blank=True)
    activo = models.BooleanField(default=True)
    fecha_registro = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de Registro",
        editable=False 
    )

    class Meta:
        verbose_name = "Proveedor Activo"
        verbose_name_plural = "Proveedores Activos"

    def __str__(self):
        return self.nombre_empresa

# ... (Clase ProveedorRegistro sin cambios) ...
class ProveedorRegistro(models.Model):
    # ... (Campos de ProveedorRegistro) ...
    nombre_empresa = models.CharField(max_length=255, verbose_name="Razón Social")
    clave = models.CharField(max_length=128, verbose_name="Contraseña de Acceso")
    rut_empresa = models.CharField(max_length=50, unique=True, verbose_name="RUT / ID Fiscal")
    contacto_principal = models.CharField(max_length=255, verbose_name="Contacto Principal")
    email_contacto = models.EmailField(unique=True, verbose_name="Email de Contacto")
    telefono = models.CharField(max_length=50, verbose_name="Teléfono")
    direccion = models.CharField(max_length=255, verbose_name="Dirección")
    
    ciudad = models.CharField(max_length=100, verbose_name="Ciudad")
    tipo = models.ForeignKey(
        TipoProveedor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Categoría de Suministro"
    )
    descripcion_oferta = models.TextField(
        verbose_name="Descripción de la Oferta",
        help_text="Detalle qué productos o servicios ofreces."
    )
    
    certificado_legal = models.FileField(
        upload_to='proveedores/documentos/legal/',
        verbose_name="Certificado Existencia Legal",
        help_text="Máx. 5MB.",
        null=True,
        blank=True
    )
    documento_fiscal = models.FileField(
        upload_to='proveedores/documentos/rut/',
        verbose_name="Copia RUT / Documento Fiscal",
        help_text="Máx. 5MB.",
        null=True,
        blank=True
    )

    fecha_solicitud = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de Solicitud",
        editable=False
    )
    aprobado = models.BooleanField(default=False, verbose_name="Aprobada")

    class Meta:
        verbose_name = "Solicitud de Registro"
        verbose_name_plural = "Solicitudes de Registro"
        ordering = ['-fecha_solicitud']
    
    def __str__(self):
        return f"Solicitud de {self.nombre_empresa}"

        