from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import RegexValidator


# ----------------------------------------------------------------------
# 1. MODELO ZONA (Para Rutas - F.8)
# ----------------------------------------------------------------------

class Zona(models.Model):
    """
    Define las zonas geográficas o comunas donde opera un repartidor.
    Útil para la asignación de pedidos (F.8).
    """
    nombre = models.CharField(
        max_length=100, 
        unique=True,
        verbose_name="Nombre de la Zona/Comuna"
    )
    
    class Meta:
        verbose_name = "Zona de Reparto"
        verbose_name_plural = "Zonas de Reparto"

    def __str__(self):
        return self.nombre


# ----------------------------------------------------------------------
# 2. MODELO REPARTIDOR (Perfil Operacional - F.8)
# ----------------------------------------------------------------------

class Repartidor(models.Model):
    """
    Modelo de perfil extendido para el Repartidor, vinculado a un usuario de Django.
    Maneja la información de contacto y el estado operativo.
    """
    
    # --- CHOICES ---
    ESTADO_OPERATIVO_CHOICES = [
        ('disponible', 'Disponible'),
        ('en_ruta', 'En Ruta de Reparto'),
        ('descanso', 'En Descanso'),
        ('inactivo', 'Inactivo/Fuera de Servicio'),
    ]

    TIPO_VEHICULO_CHOICES = [
        ('moto', 'Motocicleta'),
        ('bicicleta', 'Bicicleta'),
        ('auto', 'Automóvil'),
        ('otro', 'Otro'),
    ]

    # --- RELACIÓN CON USUARIO ---
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='repartidor_perfil',
        verbose_name="Usuario del Sistema"
    )
    
    # --- INFORMACIÓN PERSONAL Y VEHÍCULO ---
    rut = models.CharField(
        max_length=12, 
        unique=True, 
        verbose_name="RUT/Identificación"
    )
    telefono = models.CharField(
        max_length=15, 
        verbose_name="Teléfono de Contacto"
    )
    
    tipo_vehiculo = models.CharField(
        max_length=20,
        choices=TIPO_VEHICULO_CHOICES,
        default='moto',
        verbose_name="Tipo de Vehículo"
    )
    patente = models.CharField(
        max_length=10,
        unique=True,
        null=True,
        blank=True,
        verbose_name="Patente/Matrícula del Vehículo"
    )
    
    # --- ESTADO OPERACIONAL (F.8) ---
    estado_operativo = models.CharField(
        max_length=20,
        choices=ESTADO_OPERATIVO_CHOICES,
        default='inactivo',
        verbose_name="Estado Operativo Actual"
    )
    
    zona_asignada = models.ForeignKey(
        Zona, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="Zona de Reparto Primaria"
    )
    
    fecha_ingreso = models.DateTimeField(
        default=timezone.now
    )

    class Meta:
        verbose_name = "Repartidor"
        verbose_name_plural = "Repartidores"

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.get_estado_operativo_display()})"