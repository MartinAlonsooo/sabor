from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q

from .models import Categoria, Plato
# ASUMIMOS que estos formularios están definidos en restaurante/forms.py
from .forms import CategoriaForm, PlatoForm 


# ----------------------------------------------------------------------
# 1. VISTAS PÚBLICAS / CLIENTE (CATÁLOGO - F.2, F.3)
# ----------------------------------------------------------------------

def catalogo_platos(request):
    """
    Muestra la lista de platos disponibles para el cliente (Catálogo F.2).
    Solo incluye platos marcados como 'disponible_hoy' (Oferta Realista F.3).
    """
    # Filtra solo los platos que están disponibles para la venta hoy (F.3)
    platos = Plato.objects.filter(disponible_hoy=True).order_by('categoria__nombre', 'nombre')
    categorias = Categoria.objects.all()

    # Filtro opcional por categoría
    categoria_id = request.GET.get('categoria')
    if categoria_id:
        platos = platos.filter(categoria_id=categoria_id)

    context = {
        'platos': platos,
        'categorias': categorias,
        'categoria_seleccionada': categoria_id
    }
    return render(request, 'restaurante/catalogo_platos.html', context)


def detalle_plato(request, plato_id):
    """
    Muestra el detalle de un plato específico.
    Útil para el cliente para ver descripción, precio y disponibilidad detallada.
    """
    plato = get_object_or_404(Plato, id=plato_id)
    
    context = {
        'plato': plato
    }
    return render(request, 'restaurante/detalle_plato.html', context)


# ----------------------------------------------------------------------
# 2. VISTAS DE GESTIÓN ADMINISTRATIVA (ADMINISTRADOR)
# ----------------------------------------------------------------------

# --- GESTIÓN DE CATEGORÍAS ---

@login_required
# @role_required('administrador') 
def lista_categorias_admin(request):
    """Lista todas las categorías para la gestión."""
    categorias = Categoria.objects.all().order_by('nombre')
    context = {
        'categorias': categorias
    }
    return render(request, 'restaurante/admin/lista_categorias.html', context)


@login_required
# @role_required('administrador') 
def crear_editar_categoria(request, categoria_id=None):
    """Crea o edita una categoría."""
    if categoria_id:
        categoria = get_object_or_404(Categoria, id=categoria_id)
    else:
        categoria = None

    if request.method == 'POST':
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            form.save()
            messages.success(request, "Categoría guardada con éxito.")
            return redirect('restaurante:lista_categorias_admin')
        else:
            messages.error(request, "Error al guardar la categoría.")
    else:
        form = CategoriaForm(instance=categoria)
        
    context = {
        'form': form,
        'es_edicion': categoria_id is not None
    }
    return render(request, 'restaurante/admin/crear_editar_categoria.html', context)


# --- GESTIÓN DE PLATOS (F.2) ---

@login_required()
# @role_required('administrador') 
def lista_platos_admin(request):
    """Lista todos los platos para la gestión administrativa."""
    platos = Plato.objects.all().order_by('nombre')
    context = {
        'platos': platos
    }
    return render(request, 'restaurante/admin/lista_platos.html', context)


@login_required
# @role_required('administrador') 
def crear_editar_plato(request, plato_id=None):
    """Crea o edita un plato, incluyendo su stock y disponibilidad inicial."""
    if plato_id:
        plato = get_object_or_404(Plato, id=plato_id)
    else:
        plato = None

    if request.method == 'POST':
        form = PlatoForm(request.POST, instance=plato)
        if form.is_valid():
            form.save()
            messages.success(request, "Plato guardado con éxito.")
            return redirect('restaurante/admin/lista_platos_admin')
        else:
            messages.error(request, "Error al guardar el plato.")
    else:
        form = PlatoForm(instance=plato)
        
    context = {
        'form': form,
        'es_edicion': plato_id is not None
    }
    return render(request, 'restaurante/admin/crear_editar_plato.html', context)


@login_required
def dashboard_view(request):
    context = {
        'total_pedidos': 145,
        'saldo_actual': 50.00,
        'pedidos_pendientes': 3,
        'platos_favoritos': 8,
        'cuenta': {
            'saldo': 50.00,
            'consumo_mes': 120.50,
            'ultima_recarga': '2024-01-15',
            'porcentaje_uso': 70,
            'empresa': {'nombre': 'Empresa ABC'}
        },
        'pedidos_recientes': []
    }
    return render(request, 'restaurante/dashboard.html', context)

@login_required
def gestion_platos_view(request):
    return render(request, 'restaurante/gestion_platos.html')

@login_required
def agregar_plato_view(request):
    return render(request, 'restaurante/agregar_plato.html')

@login_required
def editar_plato_view(request, plato_id):
    return render(request, 'restaurante/editar_plato.html')

@login_required
def eliminar_plato_view(request, plato_id):
    # Lógica de eliminación
    return redirect('restaurante/gestion_platos')

