from django import forms

# Importamos los modelos de esta aplicación
from .models import Categoria, Plato 
# Asumimos que Proveedor se importará si se descomenta en el modelo Plato
# from proveedores.models import Proveedor 


# --- Widgets para Estilos Bootstrap (Reutilizados de otras apps) ---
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

class CustomCheckbox(forms.CheckboxInput):
    """Widget base de Checkbox con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-check-input'})
        super().__init__(*args, **kwargs)


# ----------------------------------------------------------------------
# 1. FORMULARIO DE CATEGORÍA
# ----------------------------------------------------------------------

class CategoriaForm(forms.ModelForm):
    """
    Formulario para crear y editar categorías de platos.
    """
    class Meta:
        model = Categoria
        fields = ['nombre', 'descripcion']
        
        widgets = {
            'nombre': CustomTextInput(attrs={'placeholder': 'Ej: Platos de Fondo, Ensaladas...'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


# ----------------------------------------------------------------------
# 2. FORMULARIO DE PLATO (CATÁLOGO F.2 / GESTIÓN F.3)
# ----------------------------------------------------------------------

class PlatoForm(forms.ModelForm):
    """
    Formulario completo para que el Administrador registre o edite un plato.
    Incluye todos los detalles y la gestión de stock inicial (F.3).
    """
    # Sobreescribimos la categoría para usar el widget custom
    categoria = forms.ModelChoiceField(
        queryset=Categoria.objects.all(),
        label="Categoría",
        widget=CustomSelect()
    )
    
    # Proveedor (Descomentar si el campo 'proveedor' está activo en el modelo Plato)
    # proveedor = forms.ModelChoiceField(
    #     queryset=Proveedor.objects.all(),
    #     required=False,
    #     label="Proveedor",
    #     widget=CustomSelect()
    # )

    class Meta:
        model = Plato
        fields = [
            'categoria', 
            # 'proveedor', # Descomentar si aplica
            'nombre', 
            'descripcion', 
            'precio', 
            'stock_disponible', 
            'disponible_hoy'
        ]
        
        widgets = {
            'nombre': CustomTextInput(),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            # Precio y Stock como campos numéricos
            'precio': CustomTextInput(attrs={'type': 'number', 'min': 0, 'placeholder': 'Precio de Venta'}),
            'stock_disponible': CustomTextInput(attrs={'type': 'number', 'min': 0, 'placeholder': 'Stock Inicial'}),
            # Checkbox
            'disponible_hoy': CustomCheckbox()
        }