from django import forms

# Importamos los modelos de esta aplicación y de otras apps
from .models import Repartidor, Zona
from pedidos.models import Pedido # Para el formulario de entrega/pago


# --- Widgets para Estilos Bootstrap (Reutilizados) ---
class CustomTextInput(forms.TextInput):
    """Widget base de TextInput con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-control'})
        super().__init__(*args, **kwargs)

class CustomSelect(forms.Select):
    """Widget base de Select con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-select'})
        super().__init__(*args, **kwargs)


# ----------------------------------------------------------------------
# 1. FORMULARIO DE GESTIÓN ADMINISTRATIVA (CRUD de Repartidores)
# ----------------------------------------------------------------------

class RepartidorForm(forms.ModelForm):
    """
    Formulario completo para que el Administrador registre o edite la 
    información de un repartidor.
    """
    class Meta:
        model = Repartidor
        fields = [
            'user', 
            'rut', 
            'telefono', 
            'tipo_vehiculo', 
            'patente', 
            'estado_operativo', 
            'zona_asignada'
        ]
        
        widgets = {
            'user': CustomSelect(),
            'rut': CustomTextInput(attrs={'placeholder': 'Ej. 12.345.678-K'}),
            'telefono': CustomTextInput(attrs={'placeholder': '+56 9 1234 5678'}),
            'tipo_vehiculo': CustomSelect(),
            'patente': CustomTextInput(attrs={'placeholder': 'ABCD-12'}),
            'estado_operativo': CustomSelect(),
            'zona_asignada': CustomSelect()
        }


# ----------------------------------------------------------------------
# 2. FORMULARIOS DE INTERFAZ DEL REPARTIDOR (F.8)
# ----------------------------------------------------------------------

class EstadoOperativoForm(forms.ModelForm):
    """
    Formulario simple para que el repartidor cambie su estado (Disponible, En Ruta, etc.).
    """
    class Meta:
        model = Repartidor
        # Solo permite modificar el estado operativo
        fields = ['estado_operativo']
        widgets = {
            'estado_operativo': CustomSelect(),
        }

class PedidoEntregaForm(forms.ModelForm):
    """
    Formulario que el repartidor utiliza para confirmar la entrega y el pago (F.8).
    
    Nota: Aunque el estado final del pedido ('entregado') se actualiza en la vista, 
    este formulario puede recoger información adicional de pago o validación.
    """
    
    # Campo adicional para simular el registro del pago recibido (si fue en efectivo)
    pago_recibido = forms.DecimalField(
        max_digits=10,
        decimal_places=0,
        required=False,
        label="Monto Recibido (si aplica)",
        widget=CustomTextInput(attrs={'placeholder': '$'}),
        help_text="Solo si el tipo de pago fue en efectivo."
    )
    
    # Campo para registrar la forma de pago final (si es necesario verificar)
    METODO_PAGO_CHOICES = [
        ('efectivo', 'Efectivo'),
        ('tarjeta', 'Tarjeta (POS)'),
        ('online', 'Pago Online Verificado'),
    ]
    metodo_pago_final = forms.ChoiceField(
        choices=METODO_PAGO_CHOICES,
        required=True,
        label="Método de Pago Final",
        widget=CustomSelect()
    )

    class Meta:
        model = Pedido
        # Aquí solo ponemos los campos de Pedido que se necesitan, o ninguno si solo usamos los campos extras
        fields = [] # La lógica principal es manejar los campos extra
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Se puede forzar que el campo 'total' sea visible para el repartidor como referencia
        if self.instance and self.instance.total:
            self.fields['total_referencia'] = forms.DecimalField(
                label="Monto a Cobrar",
                initial=self.instance.total,
                required=False,
                disabled=True,
                widget=CustomTextInput(attrs={'readonly': 'readonly'})
            )
            # Ordenamos el campo de referencia al inicio
            self.fields.keyOrder = ['total_referencia'] + list(self.fields.keyOrder)

    def clean(self):
        cleaned_data = super().clean()
        # Lógica de validación si el pago_recibido no cubre el total del pedido, etc.
        return cleaned_data