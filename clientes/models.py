from django.db import models
from django.contrib.auth.models import User
# Se elimina la importación de señales (post_save, receiver)
from django.utils import timezone
from django.db import transaction

# ----------------------------------------------------------------------
# 1. MODELO CUENTA (Gestión de Saldo - F.9, F.10)
# ----------------------------------------------------------------------

class Cuenta(models.Model):
    """
    Modelo que mantiene el saldo disponible de cada cliente. 
    """
    saldo_disponible = models.DecimalField(
        max_digits=10, 
        decimal_places=0, 
        default=0,
        verbose_name="Saldo Disponible"
    )

    class Meta:
        verbose_name = "Cuenta de Cliente"
        verbose_name_plural = "Cuentas de Clientes"

    def __str__(self):
        return f"Cuenta (Saldo: ${self.saldo_disponible})"

# ----------------------------------------------------------------------
# 2. MODELO CLIENTE (Perfil del Usuario - F.4, F.9)
# ----------------------------------------------------------------------

class Cliente(models.Model):
    """
    Modelo de perfil extendido para el cliente, vinculado a un usuario de Django.
    Contiene la información de contacto y referencia a su cuenta de saldo.
    """
    # Vinculación uno a uno con el usuario de Django (Aquí está la unicidad 'user_id')
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='cliente_perfil'
    )
    
    # Campos de Registro (F.4)
    rut = models.CharField(
        max_length=12, 
        unique=True, 
        verbose_name="RUT/Identificación",
        help_text="Identificación única del cliente."
    )
    telefono = models.CharField(
        max_length=15, 
        verbose_name="Teléfono de Contacto"
    )
    direccion = models.CharField(
        max_length=255, 
        verbose_name="Dirección de Entrega Principal"
    )
    
    # Campo de Saldo (F.9, F.10)
    cuenta = models.OneToOneField(
        Cuenta, 
        on_delete=models.SET_NULL,
        null=True, 
        blank=True,
        verbose_name="Cuenta de Saldo"
    )

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return f"Cliente: {self.user.get_full_name() or self.user.username}"


# ----------------------------------------------------------------------
# 3. MODELO MENÚ SEMANAL (F.5, F.10)
# ----------------------------------------------------------------------
# El modelo MenuSemanal es aceptable tal como está, ya que su vinculación 
# es con el modelo Cliente, no directamente con User.

class MenuSemanal(models.Model):
    """
    Modelo para almacenar la configuración de platos preferidos por el cliente.
    """
    cliente = models.OneToOneField(
        Cliente, 
        on_delete=models.CASCADE, 
        related_name='menu_config',
        verbose_name="Cliente Asociado"
    )
    
    configuracion_json = models.JSONField(
        default=dict,
        blank=True,
        verbose_name="Configuración de Platos por Período"
    )
    
    activo = models.BooleanField(
        default=False,
        verbose_name="Generación Automática Activa",
        help_text="Si está activo, el sistema puede sugerir o generar pedidos basados en esta configuración."
    )
    
    fecha_ultima_actualizacion = models.DateTimeField(
        auto_now=True
    )

    class Meta:
        verbose_name = "Configuración de Menú Semanal"
        verbose_name_plural = "Configuraciones de Menú Semanal"

    def __str__(self):
        estado = "Activo" if self.activo else "Inactivo"
        return f"Menú Config. de {self.cliente.user.username} ({estado})"

# ----------------------------------------------------------------------
# ⚠️ SEÑALES ELIMINADAS O MOVIDAS
# ----------------------------------------------------------------------
# La señal @receiver(post_save, sender=User) ha sido ELIMINADA.
# Toda la lógica de creación de Cliente y Cuenta debe residir en
# RegistroClienteForm.save() (y debe usar transaction.atomic()).
# Esto previene el conflicto de doble creación y el error (1062).