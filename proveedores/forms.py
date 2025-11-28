from django import forms
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory
from django.contrib.auth.models import User
from django.contrib import admin

# Importamos los modelos de esta aplicación y de otras apps
from .models import Proveedor, TipoProveedor, ProveedorRegistro
# Asumimos que Plato viene de 'restaurante'
# Si esta línea causa error por falta de la app 'restaurante', coméntala.
try:
    from restaurante.models import Plato 
except ImportError:
    class Plato: # Mock para que el Formset compile
        pass 

# --- Widgets para Estilos Bootstrap/Tailwind ---
class CustomTextInput(forms.TextInput):
    """Widget base con clase Bootstrap/Tailwind."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({
            'class': 'form-control rounded-lg shadow-sm focus:ring-green-500 focus:border-green-500'
        })
        super().__init__(*args, **kwargs)

class CustomTextarea(forms.Textarea):
    """Widget base para Textarea con clase Bootstrap/Tailwind."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({
            'class': 'form-control rounded-lg shadow-sm focus:ring-green-500 focus:border-green-500',
            'rows': 4 # Tamaño por defecto
        })
        super().__init__(*args, **kwargs)

class CustomSelect(forms.Select):
    """Widget base de Select con clase Bootstrap/Tailwind."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({
            'class': 'form-select rounded-lg shadow-sm focus:ring-green-500 focus:border-green-500'
        })
        super().__init__(*args, **kwargs)

class CustomCheckbox(forms.CheckboxInput):
    """Widget base de Checkbox con clase Bootstrap/Tailwind."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-check-input'})
        super().__init__(*args, **kwargs)


# ----------------------------------------------------------------------
# 1. FORMULARIO DE SOLICITUD DE REGISTRO PÚBLICO (F.2)
# ----------------------------------------------------------------------

class ProveedorRegistroForm(forms.ModelForm):
    class Meta:
        model = ProveedorRegistro
        fields = [
            'nombre_empresa', 'rut_empresa', 'contacto_principal', 'clave',
            'email_contacto', 'telefono', 'direccion', 'ciudad',
            'tipo', 'descripcion_oferta', 'certificado_legal', 'documento_fiscal'
        ]
        
    def clean_rut_empresa(self):
        rut = self.cleaned_data.get('rut_empresa')
        # Verifica que no exista en Proveedores activos
        if Proveedor.objects.filter(rut_empresa=rut).exists():
            raise forms.ValidationError("Este RUT ya está registrado como proveedor activo.")
        # Verifica que no exista en solicitudes pendientes
        if ProveedorRegistro.objects.filter(rut_empresa=rut, aprobado=False).exists():
            raise forms.ValidationError("Ya existe una solicitud pendiente con este RUT.")
        return rut
    
    def clean_email_contacto(self):
        email = self.cleaned_data.get('email_contacto')
        # Verifica que no exista en Proveedores activos
        if Proveedor.objects.filter(email_contacto=email).exists():
            raise forms.ValidationError("Este email ya está registrado como proveedor activo.")
        # Verifica que no exista en solicitudes pendientes
        if ProveedorRegistro.objects.filter(email_contacto=email, aprobado=False).exists():
            raise forms.ValidationError("Ya existe una solicitud pendiente con este email.")
        return email

# ----------------------------------------------------------------------
# 2. FORMULARIO DE GESTIÓN ADMINISTRATIVA O PERFIL DE PROVEEDOR (F.1)
# ----------------------------------------------------------------------
# Este formulario permanece sin cambios ya que gestiona el modelo Proveedor
class ProveedorForm(forms.ModelForm):
    """
    Formulario completo para que el Administrador registre o edite la 
    información de un proveedor (F.1), incluyendo la vinculación de Usuario.
    """
    # Sobreescribimos el campo 'tipo' y 'user' para el widget CustomSelect
    tipo = forms.ModelChoiceField(
        queryset=TipoProveedor.objects.all(), 
        required=False,
        label="Clasificación",
        widget=CustomSelect()
    )
    user = forms.ModelChoiceField(
        queryset=User.objects.all().order_by('username'),
        required=False,
        label="Usuario del Sistema Vinculado",
        help_text="Opcional: Vincula este perfil de proveedor a un usuario existente.",
        widget=CustomSelect()
    )


    class Meta:
        model = Proveedor
        fields = [
            'user', 
            'nombre_empresa', 
            'rut_empresa', 
            'contacto_principal', 
            'email_contacto', 
            'telefono', 
            'direccion',
            'tipo',
            'activo',
        ]
        
        widgets = {
            'nombre_empresa': CustomTextInput(attrs={'placeholder': 'Razón Social'}),
            'rut_empresa': CustomTextInput(attrs={'placeholder': 'Ej. 76.213.456-1'}),
            'contacto_principal': CustomTextInput(attrs={'placeholder': 'Nombre y Apellido'}),
            'email_contacto': CustomTextInput(attrs={'placeholder': 'ejemplo@proveedor.cl'}),
            'telefono': CustomTextInput(attrs={'placeholder': '+56 9...'}),
            'direccion': CustomTextInput(attrs={'placeholder': 'Calle, Número, Comuna'}),
            'activo': CustomCheckbox(),
        }

# ----------------------------------------------------------------------
# 3. FORMSET PARA GESTIÓN DE OFERTA (F.3)
# ----------------------------------------------------------------------

class OfertaPlatoForm(forms.ModelForm):
    """
    Formulario para una sola línea de plato, usado por el proveedor para 
    actualizar la disponibilidad (F.3).
    """
    class Meta:
        model = Plato
        # Solo permitimos al proveedor editar estos campos en su panel:
        fields = ['nombre', 'precio', 'stock_disponible', 'disponible_hoy'] 
        
        widgets = {
            'nombre': forms.TextInput(attrs={'readonly': 'readonly', 'class': 'form-control'}), 
            'precio': forms.NumberInput(attrs={'min': 0, 'class': 'form-control'}),
            'stock_disponible': forms.NumberInput(attrs={'min': 0, 'class': 'form-control'}),
            'disponible_hoy': CustomCheckbox()
        }
        
# Formset para que el proveedor edite todos sus platos en una sola vista (F.3)
try:
    OfertaPlatoFormset = inlineformset_factory(
        parent_model=Proveedor, 
        model=Plato, 
        form=OfertaPlatoForm, 
        extra=0, 
        can_delete=False 
    )
except NameError:
    OfertaPlatoFormset = None

    