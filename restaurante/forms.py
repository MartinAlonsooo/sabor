# restaurante/forms.py

from django import forms
from django.utils.text import slugify
from .models import Plato, Categoria

# --- Widgets para Estilos Bootstrap ---
class CustomTextInput(forms.TextInput):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-control'})
        super().__init__(*args, **kwargs)

class CustomSelect(forms.Select):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-select'})
        super().__init__(*args, **kwargs)

class CustomCheckbox(forms.CheckboxInput):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('attrs', {}).update({'class': 'form-check-input'})
        super().__init__(*args, **kwargs)


class PlatoForm(forms.ModelForm):
    """
    Formulario completo para que el Administrador registre o edite un plato.
    """
    # ✅ Campo de categoría con choices DINÁMICAS
    categoria = forms.ChoiceField(
        label="Categoría",
        widget=CustomSelect()
    )
    
    # Campo de imagen
    imagen = forms.ImageField(
        required=False,
        label="Imagen del Plato",
        help_text="Formatos permitidos: JPG, PNG, WEBP",
        widget=forms.FileInput(attrs={'class': 'form-control', 'accept': 'image/*'})
    )
    
    class Meta:
        model = Plato
        fields = [
            'categoria', 
            'nombre', 
            'descripcion', 
            'imagen',
            'precio', 
            'stock_disponible', 
            'disponible_hoy'
        ]
        
        widgets = {
            'nombre': CustomTextInput(),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'precio': CustomTextInput(attrs={
                'type': 'number', 
                'min': 0, 
                'step': '1',
                'placeholder': 'Precio de Venta'
            }),
            'stock_disponible': CustomTextInput(attrs={
                'type': 'number', 
                'min': 0,
                'placeholder': 'Stock Inicial'
            }),
            'disponible_hoy': CustomCheckbox()
        }
        
        labels = {
            'nombre': 'Nombre del Plato',
            'descripcion': 'Descripción',
            'precio': 'Precio',
            'stock_disponible': 'Stock Disponible',
            'disponible_hoy': 'Disponible para la venta hoy',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # ✅ CARGAR CHOICES DINÁMICAMENTE
        # Combinar las choices base con las nuevas categorías del admin
        choices_dinamicas = list(Plato.CATEGORIA_CHOICES)
        
        # Obtener slugs de las categorías base para no duplicar
        slugs_base = [choice[0] for choice in Plato.CATEGORIA_CHOICES]
        
        # Agregar categorías nuevas creadas por el admin
        categorias_nuevas = Categoria.objects.filter(activo=True).order_by('orden', 'nombre')
        
        for cat in categorias_nuevas:
            slug = slugify(cat.nombre)
            # Solo agregar si no está en las base
            if slug not in slugs_base:
                choices_dinamicas.append((slug, f"{cat.emoji} {cat.nombre}"))
        
        # Asignar las choices dinámicas al campo
        self.fields['categoria'].choices = choices_dinamicas


class CategoriaForm(forms.ModelForm):
    """
    Formulario para crear y editar categorías
    """
    
    # ✅ LISTA DE EMOJIS SUGERIDOS para selector rápido
    EMOJIS_SUGERIDOS = [
        ('🏪', '🏪 Abarrotes'),
        ('🥤', '🥤 Bebidas'),
        ('🧹', '🧹 Limpieza'),
        ('🥖', '🥖 Panadería'),
        ('🥛', '🥛 Lácteos'),
        ('🥩', '🥩 Carnes'),
        ('🥗', '🥗 Verduras'),
        ('🍎', '🍎 Frutas'),
        ('🍰', '🍰 Postres'),
        ('🍕', '🍕 Comida Rápida'),
        ('🍜', '🍜 Sopas'),
        ('🧊', '🧊 Congelados'),
        ('🍪', '🍪 Snacks'),
        ('🧴', '🧴 Cuidado Personal'),
        ('🐟', '🐟 Pescados'),
        ('🍖', '🍖 Embutidos'),
        ('☕', '☕ Café/Té'),
        ('🍷', '🍷 Licores'),
        ('📦', '📦 Otros'),
    ]
    
    emoji = forms.ChoiceField(
        choices=EMOJIS_SUGERIDOS,
        initial='📦',
        widget=forms.Select(attrs={
            'class': 'form-select',
            'style': 'font-size: 1.2rem;'
        }),
        label='Emoji de la Categoría',
        help_text='Selecciona un emoji representativo'
    )
    
    activo = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        }),
        label='Categoría Activa',
        help_text='Desmarcar para ocultar la categoría sin eliminarla'
    )
    
    orden = forms.IntegerField(
        initial=0,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'min': 0,
            'placeholder': '0'
        }),
        label='Orden de visualización',
        help_text='Número para ordenar (menor aparece primero)'
    )
    
    class Meta:
        model = Categoria
        fields = ['nombre', 'emoji', 'descripcion', 'activo', 'orden']
        
        widgets = {
            'nombre': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ej: Postres, Bebidas, Entradas...',
                'maxlength': 100
            }),
            'descripcion': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Descripción opcional de la categoría...',
                'rows': 4
            })
        }
        
        labels = {
            'nombre': 'Nombre de la Categoría',
            'descripcion': 'Descripción'
        }
        
        help_texts = {
            'nombre': 'Nombre único para identificar la categoría',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Si estamos editando una categoría existente, preseleccionar su emoji
        if self.instance.pk and self.instance.emoji:
            self.fields['emoji'].initial = self.instance.emoji
    
    def clean_nombre(self):
        """Validación personalizada para el nombre"""
        nombre = self.cleaned_data.get('nombre')
        
        if nombre:
            nombre = nombre.strip()
            
            # Verificar que no exista otra categoría con el mismo nombre
            qs = Categoria.objects.filter(nombre__iexact=nombre)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            
            if qs.exists():
                raise forms.ValidationError('Ya existe una categoría con este nombre.')
        
        return nombre