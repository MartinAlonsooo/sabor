# clientes/forms.py
from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.forms import inlineformset_factory
import re
from django.contrib.auth import get_user_model
from django.db import transaction

# Importaciones de modelos
from .models import Cliente, MenuSemanal, Cuenta

# ----------------------------------------------------------------------
# WIDGETS PERSONALIZADOS BOOTSTRAP
# ----------------------------------------------------------------------

class CustomTextInput(forms.TextInput):
    """Widget base con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-control form-control-custom'})
        super().__init__(*args, **kwargs)

class CustomPasswordInput(forms.PasswordInput):
    """Widget base de Password con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-control form-control-custom'})
        super().__init__(*args, **kwargs)

class CustomEmailInput(forms.EmailInput):
    """Widget base de Email con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-control form-control-custom'})
        super().__init__(*args, **kwargs)

class CustomSelect(forms.Select):
    """Widget base de Select con clase Bootstrap."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-select form-control-custom'})
        super().__init__(*args, **kwargs)


# ----------------------------------------------------------------------
# FORMULARIOS DE AUTENTICACIÓN (F.4)
# ----------------------------------------------------------------------

class LoginClienteForm(AuthenticationForm):
    """
    Formulario de inicio de sesión mejorado con validaciones.
    """
    username = forms.EmailField(
        label='Correo Electrónico',
        widget=CustomEmailInput(attrs={
            'placeholder': 'tu@email.com',
            'autocomplete': 'email'
        })
    )
    
    password = forms.CharField(
        label='Contraseña',
        widget=CustomPasswordInput(attrs={
            'placeholder': '••••••••',
            'autocomplete': 'current-password'
        })
    )
    
    remember = forms.BooleanField(
        required=False,
        label='Recordarme',
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Cambiar el nombre del campo username a email para el template
        self.fields['username'].label = 'Correo Electrónico'


class RegistroClienteForm(forms.Form):
    # Campos del User (Ahora con Widgets y Placeholders)
    username = forms.CharField(
        label='Nombre de Usuario',
        max_length=150, 
        required=True,
        widget=CustomTextInput(attrs={'placeholder': 'usuario_unico'}) # Añadir widget y placeholder
    )
    first_name = forms.CharField(
        label='Nombre',
        max_length=150, 
        required=True,
        widget=CustomTextInput(attrs={'placeholder': 'Juan'}) # Añadir widget y placeholder
    )
    last_name = forms.CharField(
        label='Apellido',
        max_length=150, 
        required=True,
        widget=CustomTextInput(attrs={'placeholder': 'Pérez'}) # Añadir widget y placeholder
    )
    email = forms.EmailField(
        label='Email',
        required=True,
        widget=CustomEmailInput(attrs={'placeholder': 'tu@email.com'}) # Añadir widget y placeholder
    )
    
    # Campos del Cliente
    rut = forms.CharField(
        label='RUT/Identificación',
        max_length=12, 
        required=True,
        widget=CustomTextInput(attrs={'placeholder': '12.345.678-9'}) # Añadir widget y placeholder
    )
    telefono = forms.CharField(
        label='Teléfono',
        max_length=15, 
        required=True,
        widget=CustomTextInput(attrs={'placeholder': '+56912345678'}) # Añadir widget y placeholder
    )
    direccion = forms.CharField(
        label='Dirección de Entrega',
        max_length=255, 
        required=True,
        widget=CustomTextInput(attrs={'placeholder': 'Calle Principal 123, Oficina 456'}) # Añadir widget y placeholder
    )
    
    # Contraseñas
    password = forms.CharField(
        label='Contraseña',
        widget=CustomPasswordInput(attrs={'placeholder': '••••••••'}), # Añadir widget y placeholder
        required=True
    )
    password2 = forms.CharField(
        label='Confirmar Contraseña',
        widget=CustomPasswordInput(attrs={'placeholder': '••••••••'}), # Añadir widget y placeholder
        required=True
    )
    
    def clean_password2(self):
        password1 = self.cleaned_data.get('password')
        password2 = self.cleaned_data.get('password2')
        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('Las contraseñas no coinciden')
        return password2
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('Este nombre de usuario ya existe')
        return username
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Este email ya está registrado')
        return email
    
    def clean_rut(self):
        rut = self.cleaned_data.get('rut')
        if Cliente.objects.filter(rut=rut).exists():
            raise forms.ValidationError('Este RUT ya está registrado')
        return rut
    
    User = get_user_model()
    
    def save(self):
        # 1. Crear el User

        with transaction.atomic():
         user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name'],
            password=self.cleaned_data['password']
        )
        
        # 2. Crear la Cuenta
        cuenta = Cuenta.objects.create()
        
        # 3. Crear el Cliente y vincularlo
        cliente = Cliente.objects.create(
            user=user,
            rut=self.cleaned_data['rut'],
            telefono=self.cleaned_data['telefono'],
            direccion=self.cleaned_data['direccion'],
            cuenta=cuenta
        )
        
        return cliente

# ----------------------------------------------------------------------
# FORMULARIOS DE PERFIL
# ----------------------------------------------------------------------

class ActualizarPerfilForm(forms.ModelForm):
    """
    Formulario para actualizar datos del perfil del cliente
    """
    first_name = forms.CharField(
        label='Nombre',
        max_length=150,
        widget=CustomTextInput()
    )
    
    last_name = forms.CharField(
        label='Apellido',
        max_length=150,
        widget=CustomTextInput()
    )
    
    email = forms.EmailField(
        label='Correo Electrónico',
        widget=CustomEmailInput(),
        disabled=True,  # No permitir cambiar email
        help_text='El email no puede ser modificado'
    )
    
    class Meta:
        model = Cliente
        fields = ['telefono', 'direccion']
        widgets = {
            'telefono': CustomTextInput(),
            'direccion': CustomTextInput()
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user:
            self.fields['first_name'].initial = self.user.first_name
            self.fields['last_name'].initial = self.user.last_name
            self.fields['email'].initial = self.user.email
    
    def save(self, commit=True):
        cliente = super().save(commit=False)
        
        if self.user:
            self.user.first_name = self.cleaned_data['first_name']
            self.user.last_name = self.cleaned_data['last_name']
            if commit:
                self.user.save()
        
        if commit:
            cliente.save()
        
        return cliente


# ----------------------------------------------------------------------
# FORMULARIOS DE MENÚ SEMANAL (F.5, F.10)
# ----------------------------------------------------------------------

class MenuSemanalForm(forms.ModelForm):
    """
    Formulario para configurar el menú semanal del cliente.
    """
    activo = forms.BooleanField(
        label='Activar Menú Semanal (Generación automática de pedidos)',
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'})
    )
    
    configuracion_json = forms.CharField(
        label='Configuración de Platos por Día',
        widget=forms.HiddenInput(),
        required=False,
        help_text='Se gestiona automáticamente con la interfaz'
    )
    
    class Meta:
        model = MenuSemanal
        fields = ['activo', 'configuracion_json']
    
    def __init__(self, *args, **kwargs):
        self.cliente = kwargs.pop('cliente', None)
        super().__init__(*args, **kwargs)
    
    def clean_configuracion_json(self):
        """Valida que la configuración JSON sea válida"""
        import json
        config = self.cleaned_data.get('configuracion_json', '{}')
        
        try:
            json.loads(config) if config else {}
        except json.JSONDecodeError:
            raise ValidationError('Configuración inválida')
        
        return config


# ----------------------------------------------------------------------
# FORMULARIO DE RECARGA DE SALDO
# ----------------------------------------------------------------------

class RecargaSaldoForm(forms.Form):
    """
    Formulario para que el administrador recargue saldo a una cuenta
    """
    monto = forms.DecimalField(
        label='Monto a Recargar',
        max_digits=10,
        decimal_places=0,
        min_value=1,
        widget=CustomTextInput(attrs={
            'placeholder': '50000',
            'type': 'number'
        }),
        help_text='Ingrese el monto en pesos chilenos'
    )
    
    comentario = forms.CharField(
        label='Comentario',
        max_length=255,
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Motivo de la recarga...'
        })
    )

class ClienteProfileForm(forms.ModelForm):
    class Meta:
        model = Cliente
        # Excluir 'user' y 'cuenta' porque se manejan en la vista (request.user)
        # y no se deben exponer al usuario final directamente.
        exclude = ('user', 'cuenta',) 
        fields = ('rut', 'telefono', 'direccion')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Añadir clases de estilo de ejemplo para que el formulario se vea bien
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control rounded-lg shadow-sm focus:ring-indigo-500 focus:border-indigo-500'})