from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator

# Importamos los modelos de las aplicaciones relacionadas:
from clientes.models import Cliente
from restaurante.models import Plato
from repartidores.models import Repartidor



class Pedido(models.Model):
    """
    Modelo principal para registrar un pedido de un cliente. 
    Cubre F.5 (Realizar Pedido), F.6 (Detalle), F.10 (Historial).
    """
    
    # --- CHOICES ---
    ESTADOS_CHOICES = [
        ('pendiente', 'Pendiente de Pago'),
        ('en_preparacion', 'En Preparación'),
        ('en_ruta', 'En Ruta de Entrega'),
        ('entregado', 'Entregado'),
        ('cancelado', 'Cancelado'),
    ]
    
    ENTREGA_CHOICES = [
        ('domicilio', 'Entrega a Domicilio'),
        ('retiro_local', 'Retiro en Local'),
    ]
    
    # --- RELACIONES ---
    cliente = models.ForeignKey(
        Cliente, 
        on_delete=models.CASCADE, 
        related_name='pedidos_realizados',
        verbose_name="Cliente"
    )
    
    # F.8: CAMPO REPARTIDOR (Fusionado de la Opción A)
    repartidor = models.ForeignKey(
        Repartidor, # Referencia directa a la clase importada
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        verbose_name="Repartidor Asignado"
    )

    # --- CAMPOS DE GESTIÓN ---
    fecha_pedido = models.DateTimeField(
        default=timezone.now, 
        verbose_name="Fecha de Creación del Pedido"
    )
    
    fecha_entrega_programada = models.DateTimeField(
        verbose_name="Fecha y Hora de Entrega Programada"
    )
    
    total = models.DecimalField(
        max_digits=10, 
        decimal_places=0, 
        default=0,
        verbose_name="Monto Total"
    )
    
    estado = models.CharField(
        max_length=20, 
        choices=ESTADOS_CHOICES, 
        default='pendiente',
        verbose_name="Estado Actual"
    )
    
    tipo_entrega = models.CharField(
        max_length=20, 
        choices=ENTREGA_CHOICES, 
        default='domicilio',
        verbose_name="Tipo de Entrega"
    )

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ['-fecha_pedido']

    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.user.username}"


class DetallePedido(models.Model):
    """
    Representa una línea de producto dentro de un pedido.
    """
    # Vinculación al pedido principal
    pedido = models.ForeignKey(
        Pedido, 
        on_delete=models.CASCADE, 
        related_name='detalles',
        verbose_name="Pedido"
    )
    
    # Vinculación al plato (F.2)
    plato = models.ForeignKey(
        Plato, 
        on_delete=models.PROTECT, 
        verbose_name="Plato Solicitado"
    )
    
    cantidad = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Cantidad"
    )
    
    precio_unitario = models.DecimalField(
        max_digits=10, 
        decimal_places=0,
        verbose_name="Precio al momento del pedido"
    )

    class Meta:
        verbose_name = "Detalle de Pedido"
        verbose_name_plural = "Detalles de Pedidos"
        # Restricción: Un plato solo puede aparecer una vez por pedido.
        unique_together = ('pedido', 'plato') 

    def __str__(self):
        return f"{self.cantidad} x {self.plato.nombre} ({self.pedido.id})"
    
    

