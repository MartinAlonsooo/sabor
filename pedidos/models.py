from django.db import models
from django.utils import timezone
from django.core.validators import MinValueValidator

# ✅ ELIMINAMOS TODOS LOS IMPORTS DE MODELOS
# from clientes.models import Cliente  ← ELIMINAR
# from restaurante.models import Plato  ← ELIMINAR
# from repartidores.models import Repartidor  ← ELIMINAR


class Pedido(models.Model):
    ESTADOS_CHOICES = [
        ('pendiente', 'Pendiente'),
        ('confirmado', 'Confirmado'),
        ('en_preparacion', 'En Preparación'),
        ('en_ruta', 'En Ruta'),
        ('entregado', 'Entregado'),
        ('cancelado', 'Cancelado'),
    ]
    
    TIPO_ENTREGA_CHOICES = [
        ('domicilio', 'A Domicilio'),
        ('retiro', 'Retiro en Local'),
    ]
    
    METODO_PAGO_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('tarjeta', 'Tarjeta de Crédito'),
        ('transferencia', 'Transferencia'),
        ('cuenta', 'Cuenta de Cliente'),
    ]
    
    # ✅ Usar string reference en lugar de import directo
    cliente = models.ForeignKey(
        'clientes.Cliente',  # String reference
        on_delete=models.CASCADE, 
        related_name='pedidos'
    )
    
    fecha_pedido = models.DateTimeField(default=timezone.now)
    estado = models.CharField(max_length=20, choices=ESTADOS_CHOICES, default='pendiente')
    
    # Información de entrega
    tipo_entrega = models.CharField(max_length=20, choices=TIPO_ENTREGA_CHOICES, default='domicilio')
    direccion_entrega = models.CharField(max_length=255, blank=True, null=True)
    comuna = models.CharField(max_length=100, blank=True, null=True)
    region = models.CharField(max_length=100, blank=True, null=True)
    fecha_entrega = models.DateField(blank=True, null=True)
    hora_entrega = models.CharField(max_length=50, blank=True, null=True)
    referencia = models.TextField(blank=True, null=True)
    
    # Pago
    metodo_pago = models.CharField(max_length=20, choices=METODO_PAGO_CHOICES, default='efectivo')
    observaciones = models.TextField(blank=True, null=True)
    
    # Costos
    subtotal = models.DecimalField(max_digits=10, decimal_places=0, default=0)
    costo_envio = models.DecimalField(max_digits=10, decimal_places=0, default=2000)
    total = models.DecimalField(max_digits=10, decimal_places=0, default=0)
    
    # ✅ OPCIONAL: Si necesitas repartidor
    repartidor = models.ForeignKey(
        'repartidores.Repartidor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='pedidos'
    )
    
    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ['-fecha_pedido']
    
    def __str__(self):
        return f"Pedido #{self.id} - {self.cliente.user.username}"
    
    def calcular_total(self):
        """Calcula el total del pedido basado en los detalles"""
        self.subtotal = sum(detalle.subtotal for detalle in self.detalles.all())
        if self.tipo_entrega == 'retiro':
            self.costo_envio = 0
        self.total = self.subtotal + self.costo_envio
        self.save()


class DetallePedido(models.Model):
    """
    Representa una línea de producto dentro de un pedido.
    """
    pedido = models.ForeignKey(
        'Pedido',  # ✅ CORREGIDO: era 'pedido.Pedido', ahora es 'Pedido'
        on_delete=models.CASCADE, 
        related_name='detalles',
        verbose_name="Pedido"
    )
    
    plato = models.ForeignKey(
        'restaurante.Plato',  # ✅ String reference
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
    
    subtotal = models.DecimalField(
        max_digits=10, 
        decimal_places=0,
        default=0,
        verbose_name="Subtotal"
    )

    class Meta:
        verbose_name = "Detalle de Pedido"
        verbose_name_plural = "Detalles de Pedidos"
        unique_together = ('pedido', 'plato')

    def __str__(self):
        return f"{self.cantidad}x {self.plato.nombre} (Pedido #{self.pedido.id})"
    
    def save(self, *args, **kwargs):
        """Calcular subtotal automáticamente"""
        self.subtotal = self.precio_unitario * self.cantidad
        super().save(*args, **kwargs)

       