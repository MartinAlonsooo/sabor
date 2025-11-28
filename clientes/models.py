from django.db import models
from django.contrib.auth.models import User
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
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Cuenta de Cliente"
        verbose_name_plural = "Cuentas de Clientes"

    def __str__(self):
        return f"Cuenta (Saldo: ${self.saldo_disponible})"
    
    def tiene_saldo_suficiente(self, monto):
        """Verifica si hay saldo suficiente para un pago"""
        return self.saldo_disponible >= monto
    
    def recargar_saldo(self, monto):
        """Recarga saldo a la cuenta"""
        self.saldo_disponible += monto
        self.save()
        return self.saldo_disponible
    
    def descontar_saldo(self, monto):
        """Descuenta saldo de la cuenta (para pagos)"""
        if self.tiene_saldo_suficiente(monto):
            self.saldo_disponible -= monto
            self.save()
            return True
        return False
    
    def registrar_transaccion(self, tipo, monto, descripcion='', pedido=None, usuario=None):
        """Registra una transacción en el historial"""
        saldo_anterior = self.saldo_disponible
        
        if tipo in ['recarga', 'devolucion']:
            self.saldo_disponible += monto
        elif tipo in ['pago', 'ajuste']:
            self.saldo_disponible -= monto
        
        self.save()
        
        # Crear registro de transacción
        Transaccion.objects.create(
            cuenta=self,
            tipo=tipo,
            monto=monto,
            saldo_anterior=saldo_anterior,
            saldo_nuevo=self.saldo_disponible,
            descripcion=descripcion,
            pedido=pedido,
            realizado_por=usuario
        )
        
        return self.saldo_disponible

# ----------------------------------------------------------------------
# 2. MODELO CLIENTE (Perfil del Usuario - F.4, F.9)
# ----------------------------------------------------------------------

class Cliente(models.Model):
    """
    Modelo de perfil extendido para el cliente, vinculado a un usuario de Django.
    Contiene la información de contacto y referencia a su cuenta de saldo.
    """
    user = models.OneToOneField(
        User, 
        on_delete=models.CASCADE, 
        related_name='cliente_perfil'
    )
    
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
    
    cuenta = models.OneToOneField(
        'Cuenta', 
        on_delete=models.SET_NULL,
        null=True, 
        blank=True,
        verbose_name="Cuenta de Saldo"
    )
    
    # Relación con el menú semanal actualmente seleccionado
    menu_actual = models.ForeignKey(
        'MenuSemanal',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='clientes_suscritos',
        verbose_name='Menú Semanal Actual',
        help_text='Menú semanal actualmente seleccionado por el cliente'
    )

    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Registro')

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"

    def __str__(self):
        return f"Cliente: {self.user.get_full_name() or self.user.username}"
    
    @property
    def menu_config(self):
        """Alias para compatibilidad con templates existentes"""
        return self.menu_actual

# ----------------------------------------------------------------------
# 3. MODELO MENÚ SEMANAL (Menús creados por administrador)
# ----------------------------------------------------------------------

class MenuSemanal(models.Model):
    """
    Menú semanal creado por el administrador que los clientes pueden seleccionar
    """
    nombre = models.CharField(
        max_length=200,
        verbose_name='Nombre del Menú',
        help_text='Ej: Menú Semana 1 de Diciembre'
    )
    descripcion = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción general del menú'
    )
    
    # Fechas de vigencia
    fecha_inicio = models.DateField(verbose_name='Fecha Inicio')
    fecha_fin = models.DateField(verbose_name='Fecha Fin')
    
    # Platos incluidos (ManyToMany)
    platos = models.ManyToManyField(
        'restaurante.Plato',
        through='MenuSemanalDetalle',
        related_name='menus_semanales',
        verbose_name='Platos del Menú'
    )
    
    # Precio total del menú
    precio_total = models.DecimalField(
        max_digits=10,
        decimal_places=0,
        verbose_name='Precio Total',
        help_text='Precio del menú completo'
    )
    
    # Estado
    activo = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si el menú está disponible para los clientes'
    )
    
    # Imagen del menú
    imagen = models.ImageField(
        upload_to='menus/',
        null=True,
        blank=True,
        verbose_name='Imagen del Menú'
    )
    
    # Metadatos
    creado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='menus_creados',
        verbose_name='Creado Por'
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'clientes_menusemanal'
        verbose_name = 'Menú Semanal'
        verbose_name_plural = 'Menús Semanales'
        ordering = ['-fecha_inicio']
    
    def __str__(self):
        return f"{self.nombre} ({self.fecha_inicio} - {self.fecha_fin})"
    
    def esta_vigente(self):
        """Verifica si el menú está en periodo de vigencia"""
        hoy = timezone.now().date()
        return self.fecha_inicio <= hoy <= self.fecha_fin and self.activo
    
    def dias_restantes(self):
        """Días restantes de vigencia"""
        hoy = timezone.now().date()
        if hoy > self.fecha_fin:
            return 0
        return (self.fecha_fin - hoy).days

# ----------------------------------------------------------------------
# 4. MODELO TRANSACCIÓN (Historial de Movimientos)
# ----------------------------------------------------------------------

class Transaccion(models.Model):
    """
    Modelo para registrar el historial de movimientos de la cuenta
    """
    TIPO_CHOICES = [
        ('recarga', 'Recarga de Saldo'),
        ('pago', 'Pago de Pedido'),
        ('devolucion', 'Devolución'),
        ('ajuste', 'Ajuste Manual'),
    ]
    
    cuenta = models.ForeignKey(
        'Cuenta',
        on_delete=models.CASCADE,
        related_name='transacciones'
    )
    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES)
    monto = models.DecimalField(max_digits=10, decimal_places=0)
    saldo_anterior = models.DecimalField(max_digits=10, decimal_places=0)
    saldo_nuevo = models.DecimalField(max_digits=10, decimal_places=0)
    descripcion = models.CharField(max_length=255, blank=True)
    
    # pedido = models.ForeignKey(
    #     'pedidos.Pedido',
    #     on_delete=models.SET_NULL,
    #     null=True,
    #     blank=True,
    #     related_name='transacciones'
    # )
    
    realizado_por = models.ForeignKey(
        'auth.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    fecha = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Transacción"
        verbose_name_plural = "Transacciones"
        ordering = ['-fecha']
    
    def __str__(self):
        signo = '+' if self.tipo in ['recarga', 'devolucion'] else '-'
        return f"{signo}${self.monto} - {self.get_tipo_display()}"

# ----------------------------------------------------------------------
# 5. MODELO DETALLE DE MENÚ SEMANAL
# ----------------------------------------------------------------------

class MenuSemanalDetalle(models.Model):
    """
    Detalle de platos en un menú semanal (con día asignado)
    """
    DIAS_SEMANA = [
        ('lunes', 'Lunes'),
        ('martes', 'Martes'),
        ('miercoles', 'Miércoles'),
        ('jueves', 'Jueves'),
        ('viernes', 'Viernes'),
        ('sabado', 'Sábado'),
        ('domingo', 'Domingo'),
    ]
    
    menu = models.ForeignKey(
        MenuSemanal,
        on_delete=models.CASCADE,
        related_name='detalles'
    )
    plato = models.ForeignKey(
        'restaurante.Plato',
        on_delete=models.CASCADE
    )
    dia_semana = models.CharField(
        max_length=10,
        choices=DIAS_SEMANA,
        verbose_name='Día de la Semana'
    )
    orden = models.IntegerField(
        default=0,
        verbose_name='Orden',
        help_text='Orden de aparición (desayuno=1, almuerzo=2, cena=3)'
    )
    
    class Meta:
        db_table = 'clientes_menusemanaldetalle'
        verbose_name = 'Detalle de Menú'
        verbose_name_plural = 'Detalles de Menú'
        ordering = ['dia_semana', 'orden']
        unique_together = ['menu', 'plato', 'dia_semana']
    
    def __str__(self):
        return f"{self.get_dia_semana_display()} - {self.plato.nombre}"

# ----------------------------------------------------------------------
# 6. MODELO SUSCRIPCIÓN A MENÚ
# ----------------------------------------------------------------------

class SuscripcionMenu(models.Model):
    """
    Registro de clientes que tomaron un menú semanal
    """
    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.CASCADE,
        related_name='suscripciones_menu'
    )
    menu = models.ForeignKey(
        MenuSemanal,
        on_delete=models.CASCADE,
        related_name='suscripciones'
    )
    pedido = models.ForeignKey(
        'pedidos.Pedido',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='suscripcion_menu',
        verbose_name='Pedido Generado'
    )
    fecha_suscripcion = models.DateTimeField(auto_now_add=True)
    activo = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'clientes_suscripcionmenu'
        verbose_name = 'Suscripción a Menú'
        verbose_name_plural = 'Suscripciones a Menús'
        unique_together = ['cliente', 'menu']
    
    def __str__(self):
        return f"{self.cliente.user.get_full_name()} - {self.menu.nombre}"