from django import forms
from django.forms import inlineformset_factory

# Importamos los modelos de esta aplicación y de otras apps
from .models import Pedido, DetallePedido
# Asumimos que Repartidor existe en su aplicación
# from repartidores.models import Repartidor 


# --- Widgets para Estilos Bootstrap ---
class CustomSelect(forms.Select):
    """Widget base de Select con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-select'})
        super().__init__(*args, **kwargs)


# ----------------------------------------------------------------------
# 1. FORMULARIOS DE GESTIÓN DE PEDIDO (ADMIN/SUPERVISOR)
# ----------------------------------------------------------------------

class PedidoEstadoForm(forms.ModelForm):
    """
    Formulario simple para que el Administrador cambie el estado del pedido (F.6).
    """
    class Meta:
        model = Pedido
        # Solo necesitamos el campo estado
        fields = ['estado']
        widgets = {
            'estado': CustomSelect(),
        }
        

    # Nota: Aquí se pueden agregar validaciones de lógica de flujo de estado,
    # por ejemplo, no permitir pasar de 'En Preparación' a 'Entregado' sin pasar por 'En Ruta'.


class AsignarRepartidorForm(forms.ModelForm):
    """
    Formulario para asignar un repartidor al pedido (F.8).
    Asume la existencia de un modelo Repartidor.
    """
    
    # Repartidor: ModelChoiceField se genera automáticamente, pero lo definimos 
    # explícitamente para aplicar el widget y filtrado.
    # repartidor = forms.ModelChoiceField(
    #     queryset=Repartidor.objects.filter(disponible=True), # Asume un filtro de disponibilidad
    #     required=False, # Puede ser null si aún no se asigna
    #     label="Seleccionar Repartidor",
    #     widget=CustomSelect()
    # )
    
    class Meta:
        model = Pedido
        # Asume que el campo 'repartidor' está en Pedido y apunta a repartidores.Repartidor
        # fields = ['repartidor'] 
        # Si el campo no existe, usamos un placeholder para la demostración:
        fields = [] # Lista vacía si la relación está comentada en Pedido, solo para ejemplo
        
    # *******************************************************************
    # NOTA IMPORTANTE:
    # Para que este formulario funcione, debes descomentar y definir la 
    # relación con 'repartidores.Repartidor' en pedidos/models.py
    # y luego importar Repartidor aquí.
    # *******************************************************************

# ----------------------------------------------------------------------
# 2. FORMSET PARA LÍNEAS DE PEDIDO (DETALLE PEDIDO)
# ----------------------------------------------------------------------

# Aunque la creación del pedido se inicia en clientes/views.py, el Formset 
# que maneja los detalles se define aquí, ya que pertenece a los modelos de 'pedidos'.

class DetallePedidoForm(forms.ModelForm):
    """
    Formulario para una línea de detalle de pedido (usado en formsets).
    """
    class Meta:
        model = DetallePedido
        fields = ['plato', 'cantidad']
        widgets = {
            'plato': CustomSelect(),
            'cantidad': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

# Formset para manejar la creación/edición de múltiples artículos en un pedido
DetallePedidoFormset = inlineformset_factory(
    Pedido, 
    DetallePedido, 
    form=DetallePedidoForm, 
    extra=1, 
    can_delete=True
)

