from django.db import models
from django.core.validators import MinValueValidator

# Asume que el modelo Proveedor se encuentra en la aplicación 'proveedores'
# from proveedores.models import Proveedor 


class Categoria(models.Model):
    """
    Define las categorías para organizar los platos (e.g., Platos de Fondo, Ensaladas).
    """
    nombre = models.CharField(
        max_length=100, 
        unique=True,
        verbose_name="Nombre de la Categoría"
    )
    descripcion = models.TextField(
        null=True, 
        blank=True
    )

    class Meta:
        verbose_name = "Categoría de Plato"
        verbose_name_plural = "Categorías de Platos"

    def __str__(self):
        return self.nombre


class Plato(models.Model):
    """
    Modelo que representa cada plato ofrecido por el restaurante. 
    Cubre F.2 (Catálogo) y parte de F.3 (Oferta Realista).
    """
    
    # --- RELACIONES ---
    categoria = models.ForeignKey(
        Categoria, 
        on_delete=models.PROTECT, 
        related_name='platos',
        verbose_name="Categoría"
    )
    
    
    proveedor = models.ForeignKey(
         'proveedores.Proveedor', 
         on_delete=models.SET_NULL, 
         null=True, 
         blank=True,
         verbose_name="Proveedor (si aplica)"
     )

    # --- INFORMACIÓN DEL PLATO ---
    nombre = models.CharField(
        max_length=100,
        verbose_name="Nombre del Plato"
    )
    descripcion = models.TextField(
        verbose_name="Descripción"
    )
    precio = models.DecimalField(
        max_digits=8, 
        decimal_places=0, 
        validators=[MinValueValidator(0)],
        verbose_name="Precio de Venta"
    )

    # --- GESTIÓN DE OFERTA REALISTA (F.3) ---
    stock_disponible = models.PositiveIntegerField(
        default=0,
        verbose_name="Stock Disponible Hoy",
        help_text="Cantidad de unidades que se pueden vender hoy (Oferta Realista F.3)."
    )
    disponible_hoy = models.BooleanField(
        default=True,
        verbose_name="Disponible para Venta Hoy"
    )

    class Meta:
        verbose_name = "Plato"
        verbose_name_plural = "Platos"
        ordering = ['categoria', 'nombre']

    def __str__(self):
        return self.nombre