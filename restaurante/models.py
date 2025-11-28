from django.db import models
from django.utils.text import slugify

class Categoria(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True)
    
    # ✅ NUEVOS CAMPOS
    emoji = models.CharField(
        max_length=10,
        default='📦',
        verbose_name='Emoji',
        help_text='Emoji representativo de la categoría'
    )
    activo = models.BooleanField(
        default=True,
        verbose_name='Activa',
        help_text='Si está inactiva, no aparecerá en los formularios'
    )
    orden = models.IntegerField(
        default=0,
        verbose_name='Orden',
        help_text='Orden de visualización (menor número = primero)'
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'restaurante_categoria'
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'
        ordering = ['orden', 'nombre']

    def __str__(self):
        return f"{self.emoji} {self.nombre}"
    
    def get_slug(self):
        """Genera slug para usar como valor en choices"""
        return slugify(self.nombre)
    
    def total_productos(self):
        """Cuenta total de productos en esta categoría"""
        return Plato.objects.filter(categoria=self.get_slug()).count()
    
    def productos_disponibles(self):
        """Cuenta productos disponibles en esta categoría"""
        return Plato.objects.filter(categoria=self.get_slug(), disponible_hoy=True).count()


class Plato(models.Model):
    # ✅ CATEGORIA_CHOICES BASE (predefinidas - nunca se borran)
    CATEGORIA_CHOICES = [
        ('abarrotes', '🏪 Abarrotes'),
        ('bebidas', '🥤 Bebidas'),
        ('limpieza', '🧹 Limpieza'),
        ('panaderia', '🥖 Panadería'),
        ('lacteos', '🥛 Lácteos'),
    ]
    
    @staticmethod
    def get_categoria_choices():
        """
        ✅ Genera CHOICES dinámicamente:
        1. Mantiene las predefinidas (CATEGORIA_CHOICES_BASE)
        2. Agrega las nuevas del admin (de la tabla Categoria)
        """
        from django.utils.text import slugify
        
        # Empezar con las choices base
        choices = list(Plato.CATEGORIA_CHOICES)
        
        # Obtener slugs de las categorías base para evitar duplicados
        slugs_base = [choice[0] for choice in Plato.CATEGORIA_CHOICES]
        
        # Agregar categorías nuevas creadas por el admin
        categorias_nuevas = Categoria.objects.filter(activo=True).order_by('orden', 'nombre')
        
        for cat in categorias_nuevas:
            slug = slugify(cat.nombre)
            # Solo agregar si NO está en las base
            if slug not in slugs_base:
                choices.append((slug, f"{cat.emoji} {cat.nombre}"))
        
        return choices
    
    # CharField con choices que se llenan dinámicamente
    categoria = models.CharField(
        max_length=100,
        default='abarrotes',
        verbose_name='Categoría',
        help_text='Categoría del producto'
    )
    
    nombre = models.CharField(max_length=100, verbose_name='Nombre del Plato')
    descripcion = models.TextField(blank=True, verbose_name='Descripción')
    precio = models.DecimalField(
        max_digits=10, 
        decimal_places=0,
        verbose_name='Precio'
    )
    stock_disponible = models.IntegerField(
        default=0,
        verbose_name='Stock Disponible'
    )
    disponible_hoy = models.BooleanField(
        default=True,
        verbose_name='Disponible Hoy'
    )
    imagen = models.ImageField(
        upload_to='platos/',
        null=True,
        blank=True,
        verbose_name='Imagen del Plato',
        help_text='Imagen del plato (opcional)'
    )
    
    proveedor = models.ForeignKey(
        'proveedores.Proveedor',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='platos',
        verbose_name='Proveedor',
        help_text='Proveedor que suministra este producto'
    )
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'restaurante_plato'
        verbose_name = 'Plato'
        verbose_name_plural = 'Platos'
        ordering = ['-fecha_creacion']

    def __str__(self):
        return self.nombre
    
    def get_categoria_display_emoji(self):
        """Retorna el display completo de la categoría con emoji"""
        choices_dict = dict(self.get_categoria_choices())
        return choices_dict.get(self.categoria, f"📦 {self.categoria}")
    
    def get_categoria_emoji(self):
        """Retorna solo el emoji de la categoría"""
        from django.utils.text import slugify
        
        # Intentar obtener de la tabla Categoria
        try:
            cat = Categoria.objects.filter(activo=True).first()
            for categoria in Categoria.objects.filter(activo=True):
                if slugify(categoria.nombre) == self.categoria:
                    return categoria.emoji
        except:
            pass
        
        # Si no está en BD, buscar en las base
        for choice in self.CATEGORIA_CHOICES_BASE:
            if choice[0] == self.categoria:
                return choice[1].split()[0]  # Extrae el emoji
        
        return '📦'  # Default