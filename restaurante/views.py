# restaurante/views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum, Count
from datetime import datetime, timedelta, timezone
from clientes.models import Cliente
from clientes.models import MenuSemanal, MenuSemanalDetalle

from .models import Categoria, Plato
from .forms import CategoriaForm, PlatoForm


# ==================== VISTAS PÚBLICAS (CLIENTES) ====================

@login_required
def catalogo_platos(request):
    """
    Vista del catálogo de platos disponibles
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.warning(request, 'Debes completar tu perfil antes de ver el catálogo.')
        return redirect('clientes:completar_perfil')
    
    from restaurante.models import Plato
    from django.db.models import Q
    
    platos = Plato.objects.filter(disponible_hoy=True)
    
    # Filtros
    busqueda = request.GET.get('busqueda', '')
    categoria = request.GET.get('categoria', '')  # ✅ Ahora es un string
    precio = request.GET.get('precio', '')
    
    if busqueda:
        platos = platos.filter(
            Q(nombre__icontains=busqueda) | 
            Q(descripcion__icontains=busqueda)
        )
    
    # ✅ Filtrar por categoria usando el valor del choice
    if categoria:
        platos = platos.filter(categoria=categoria)
    
    if precio == 'bajo':
        platos = platos.filter(precio__lt=5000)
    elif precio == 'medio':
        platos = platos.filter(precio__gte=5000, precio__lte=15000)
    elif precio == 'alto':
        platos = platos.filter(precio__gt=15000)
    
    # Ordenar
    orden = request.GET.get('orden', '')
    if orden == 'precio-asc':
        platos = platos.order_by('precio')
    elif orden == 'precio-desc':
        platos = platos.order_by('-precio')
    elif orden == 'nombre':
        platos = platos.order_by('nombre')
    
    context = {
        'platos': platos,
        'cliente': cliente,
        'categorias': Plato.CATEGORIA_CHOICES,  # ✅ Pasar las choices al template
    }
    return render(request, 'pedidos/catalogo.html', context)


def detalle_plato(request, plato_id):
    """
    Detalle de un plato específico
    """
    plato = get_object_or_404(Plato, id=plato_id)
    
    context = {
        'plato': plato
    }
    return render(request, 'restaurante/detalle_plato.html', context)


# ==================== VISTAS DE ADMINISTRACIÓN ====================

@login_required
def lista_platos_admin(request):
    """
    Lista todos los platos para gestión administrativa
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    platos = Plato.objects.all().order_by('-id')
    
    # Filtro por búsqueda
    busqueda = request.GET.get('busqueda', '')
    if busqueda:
        platos = platos.filter(
            Q(nombre__icontains=busqueda) | 
            Q(descripcion__icontains=busqueda)
        )
    
    # Filtro por disponibilidad
    disponible = request.GET.get('disponible', '')
    if disponible == 'si':
        platos = platos.filter(disponible_hoy=True)
    elif disponible == 'no':
        platos = platos.filter(disponible_hoy=False)
    
    context = {
        'platos': platos,
        'total_platos': Plato.objects.count(),
        'platos_disponibles': Plato.objects.filter(disponible_hoy=True).count(),
    }
    return render(request, 'restaurante/admin/lista_platos.html', context)

@login_required
def crear_editar_plato(request, plato_id=None):
    """
    Crea o edita un plato
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    if plato_id:
        plato = get_object_or_404(Plato, id=plato_id)
        titulo = 'Editar Plato'
    else:
        plato = None
        titulo = 'Crear Nuevo Plato'

    if request.method == 'POST':
        # ✅ Importante: agregar request.FILES para manejar la imagen
        form = PlatoForm(request.POST, request.FILES, instance=plato)
        if form.is_valid():
            plato = form.save()
            messages.success(request, f'✓ Plato "{plato.nombre}" guardado exitosamente.')
            return redirect('restaurante:lista_platos_admin')
        else:
            messages.error(request, 'Error al guardar el plato. Revisa los campos.')
    else:
        form = PlatoForm(instance=plato)
        
    context = {
        'form': form,
        'titulo': titulo,
        'es_edicion': plato_id is not None,
        'plato': plato,
    }
    return render(request, 'restaurante/admin/crear_editar_plato.html', context)




@login_required
def eliminar_plato(request, plato_id):
    """
    Elimina un plato
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para esta acción.')
        return redirect('clientes:home_cliente')
    
    plato = get_object_or_404(Plato, id=plato_id)
    
    if request.method == 'POST':
        nombre = plato.nombre
        plato.delete()
        messages.success(request, f'✓ Plato "{nombre}" eliminado exitosamente.')
        return redirect('restaurante:lista_platos_admin')
    
    context = {
        'plato': plato
    }
    return render(request, 'restaurante/admin/confirmar_eliminar.html', context)


# ==================== GESTIÓN DE CATEGORÍAS ====================


@login_required
def lista_categorias_admin(request):
    """
    Lista todas las categorías para administración
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    # Obtener todas las categorías
    categorias = Categoria.objects.all().order_by('orden', 'nombre')
    
    # Agregar información adicional a cada categoría
    for categoria in categorias:
        slug = categoria.get_slug()
        # Contar total de productos
        categoria.total_productos = Plato.objects.filter(categoria=slug).count()
        # Contar productos disponibles
        categoria.productos_disponibles = Plato.objects.filter(
            categoria=slug,
            disponible_hoy=True
        ).count()
    
    context = {
        'categorias': categorias,
        'total_categorias': categorias.count(),
        'categorias_activas': categorias.filter(activo=True).count(),
        'categorias_inactivas': categorias.filter(activo=False).count(),
    }
    return render(request, 'restaurante/admin/lista_categorias.html', context)


@login_required
def crear_editar_categoria(request, categoria_id=None):
    """
    Crea o edita una categoría
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    if categoria_id:
        categoria = get_object_or_404(Categoria, id=categoria_id)
        titulo = 'Editar Categoría'
        es_edicion = True
    else:
        categoria = None
        titulo = 'Crear Nueva Categoría'
        es_edicion = False

    if request.method == 'POST':
        form = CategoriaForm(request.POST, instance=categoria)
        if form.is_valid():
            categoria = form.save()
            
            # Mensaje de éxito
            if es_edicion:
                messages.success(
                    request, 
                    f'✓ Categoría "{categoria.nombre}" actualizada exitosamente.'
                )
            else:
                messages.success(
                    request, 
                    f'✓ Categoría "{categoria.nombre}" creada exitosamente. '
                    f'Ya está disponible en el formulario de productos.'
                )
            
            return redirect('restaurante:lista_categorias_admin')
        else:
            messages.error(request, '❌ Error al guardar la categoría. Revisa los campos.')
    else:
        form = CategoriaForm(instance=categoria)
        
    context = {
        'form': form,
        'titulo': titulo,
        'es_edicion': es_edicion,
        'categoria': categoria
    }
    return render(request, 'restaurante/admin/crear_editar_categoria.html', context)


@login_required
def eliminar_categoria(request, categoria_id):
    """
    Elimina una categoría (solo si no tiene productos asociados)
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para realizar esta acción.')
        return redirect('clientes:home_cliente')
    
    categoria = get_object_or_404(Categoria, id=categoria_id)
    
    # Verificar si tiene productos asociados
    productos_asociados = Plato.objects.filter(categoria=categoria.get_slug()).count()
    
    if productos_asociados > 0:
        messages.error(
            request,
            f'❌ No se puede eliminar la categoría "{categoria.nombre}" porque tiene '
            f'{productos_asociados} producto(s) asociado(s). '
            f'Primero elimina o reasigna los productos.'
        )
    else:
        nombre = categoria.nombre
        categoria.delete()
        messages.success(
            request, 
            f'✓ Categoría "{nombre}" eliminada exitosamente.'
        )
    
    return redirect('restaurante:lista_categorias_admin')


@login_required
def dashboard_view(request):
    """
    Dashboard principal para administradores
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    # Obtener fecha de hoy
    hoy = datetime.now().date()
    
    # Estadísticas de pedidos
    from pedidos.models import Pedido
    
    pedidos_hoy = Pedido.objects.filter(fecha_pedido__date=hoy).count()
    pedidos_pendientes_count = Pedido.objects.filter(estado='pendiente').count()
    
    # Ventas del día
    ventas_hoy = Pedido.objects.filter(
        fecha_pedido__date=hoy,
        estado__in=['confirmado', 'en_preparacion', 'en_ruta', 'entregado']
    ).aggregate(total=Sum('total'))['total'] or 0
    
    # Pedidos pendientes (últimos 10)
    pedidos_pendientes_lista = Pedido.objects.filter(
        estado='pendiente'
    ).select_related('cliente__user').prefetch_related('detalles__plato').order_by('-fecha_pedido')[:10]
    
    # Platos más vendidos (top 5)
    from pedidos.models import DetallePedido
    platos_populares = DetallePedido.objects.values(
        'plato__nombre', 
        'plato__precio',
        'plato__id'
    ).annotate(
        total_vendido=Sum('cantidad')
    ).order_by('-total_vendido')[:5]
    
    # Total de platos en catálogo
    total_platos = Plato.objects.count()
    platos_disponibles = Plato.objects.filter(disponible_hoy=True).count()
    
    context = {
        # Estadísticas
        'pedidos_hoy': pedidos_hoy,
        'pedidos_pendientes': pedidos_pendientes_count,
        'ventas_hoy': ventas_hoy,
        'total_platos': total_platos,
        'platos_disponibles': platos_disponibles,
        
        # Listas
        'pedidos_pendientes_lista': pedidos_pendientes_lista,
        'platos_populares': platos_populares,
    }
    return render(request, 'restaurante/dashboard.html', context)



#=========================================================================================#
@login_required
def toggle_categoria_activa(request, categoria_id):
    """
    Activa/desactiva una categoría
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para realizar esta acción.')
        return redirect('clientes:home_cliente')
    
    categoria = get_object_or_404(Categoria, id=categoria_id)
    categoria.activo = not categoria.activo
    categoria.save()
    
    if categoria.activo:
        estado = "activada"
        icono = "✓"
        mensaje_extra = "Ahora aparecerá en el formulario de productos."
    else:
        estado = "desactivada"
        icono = "○"
        mensaje_extra = "Ya no aparecerá en el formulario de productos."
    
    messages.success(
        request, 
        f'{icono} Categoría "{categoria.nombre}" {estado}. {mensaje_extra}'
    )
    
    return redirect('restaurante:lista_categorias_admin')

#=========================================================================================#



@login_required
def detalle_categoria(request, categoria_id):
    """
    Muestra el detalle de una categoría con sus productos
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    categoria = get_object_or_404(Categoria, id=categoria_id)
    
    # Obtener productos de esta categoría
    productos = Plato.objects.filter(categoria=categoria.get_slug()).order_by('-fecha_creacion')
    
    # Estadísticas
    total_productos = productos.count()
    productos_disponibles = productos.filter(disponible_hoy=True).count()
    productos_sin_stock = productos.filter(stock_disponible=0).count()
    
    context = {
        'categoria': categoria,
        'productos': productos,
        'total_productos': total_productos,
        'productos_disponibles': productos_disponibles,
        'productos_sin_stock': productos_sin_stock,
    }
    return render(request, 'restaurante/admin/detalle_categoria.html', context)

#=========================================================================================#


@login_required
def reordenar_categorias(request):
    """
    Permite reordenar las categorías mediante drag & drop
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para acceder a esta sección.')
        return redirect('clientes:home_cliente')
    
    if request.method == 'POST':
        # Recibe lista de IDs en el nuevo orden
        orden_ids = request.POST.getlist('orden[]')
        
        for index, categoria_id in enumerate(orden_ids):
            Categoria.objects.filter(id=categoria_id).update(orden=index)
        
        messages.success(request, '✓ Orden de categorías actualizado exitosamente.')
        return redirect('restaurante:lista_categorias_admin')
    
    categorias = Categoria.objects.all().order_by('orden', 'nombre')
    
    context = {
        'categorias': categorias
    }
    return render(request, 'restaurante/admin/reordenar_categorias.html', context)



# ========================================
# AJAX: VERIFICAR NOMBRE ÚNICO (OPCIONAL)
# ========================================

from django.http import JsonResponse

@login_required
def verificar_nombre_categoria(request):
    """
    Verifica si un nombre de categoría ya existe (para validación en tiempo real)
    """
    if not request.user.is_staff:
        return JsonResponse({'error': 'No autorizado'}, status=403)
    
    nombre = request.GET.get('nombre', '').strip()
    categoria_id = request.GET.get('categoria_id', None)
    
    if not nombre:
        return JsonResponse({'disponible': True})
    
    # Verificar si existe
    qs = Categoria.objects.filter(nombre__iexact=nombre)
    
    # Excluir la categoría actual si es edición
    if categoria_id:
        qs = qs.exclude(id=categoria_id)
    
    existe = qs.exists()
    
    return JsonResponse({
        'disponible': not existe,
        'mensaje': f'El nombre "{nombre}" ya está en uso.' if existe else 'Nombre disponible.'
    })


#_____________________________________________________________________________________________#


@login_required
def lista_menus_admin(request):
    """Lista todos los menús semanales"""
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('clientes:home_cliente')
    
    menus = MenuSemanal.objects.all().order_by('-fecha_inicio')
    
    context = {
        'menus': menus,
        'total_menus': menus.count(),
        'menus_activos': menus.filter(activo=True).count(),
    }
    return render(request, 'restaurante/admin/lista_menus.html', context)


@login_required
def crear_menu_admin(request):
    """Crea un nuevo menú semanal"""
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('clientes:home_cliente')
    
    if request.method == 'POST':
        # Datos básicos
        nombre = request.POST.get('nombre')
        descripcion = request.POST.get('descripcion', '')
        fecha_inicio = request.POST.get('fecha_inicio')
        fecha_fin = request.POST.get('fecha_fin')
        precio_total = request.POST.get('precio_total')
        activo = request.POST.get('activo') == 'on'
        imagen = request.FILES.get('imagen')
        
        # Crear menú
        menu = MenuSemanal.objects.create(
            nombre=nombre,
            descripcion=descripcion,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            precio_total=precio_total,
            activo=activo,
            imagen=imagen,
            creado_por=request.user
        )
        
        messages.success(request, f'✓ Menú "{menu.nombre}" creado. Ahora agrega platos.')
        return redirect('restaurante:editar_menu_admin', menu_id=menu.id)
    
    context = {}
    return render(request, 'restaurante/admin/crear_menu.html', context)


@login_required
def editar_menu_admin(request, menu_id):
    """Edita un menú semanal y sus platos"""
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('clientes:home_cliente')
    
    menu = get_object_or_404(MenuSemanal, id=menu_id)
    
    if request.method == 'POST':
        # Actualizar datos básicos
        menu.nombre = request.POST.get('nombre')
        menu.descripcion = request.POST.get('descripcion', '')
        menu.fecha_inicio = request.POST.get('fecha_inicio')
        menu.fecha_fin = request.POST.get('fecha_fin')
        menu.precio_total = request.POST.get('precio_total')
        menu.activo = request.POST.get('activo') == 'on'
        
        if request.FILES.get('imagen'):
            menu.imagen = request.FILES.get('imagen')
        
        menu.save()
        messages.success(request, f'✓ Menú "{menu.nombre}" actualizado.')
        return redirect('restaurante:editar_menu_admin', menu_id=menu.id)
    
    # Obtener platos disponibles
    from restaurante.models import Plato
    platos_disponibles = Plato.objects.filter(disponible_hoy=True)
    
    # ✅ Crear lista en lugar de diccionario (sin necesidad de templatetag)
    dias_con_platos = []
    for dia_value, dia_nombre in MenuSemanalDetalle.DIAS_SEMANA:
        platos = menu.detalles.filter(dia_semana=dia_value).order_by('orden')
        dias_con_platos.append({
            'value': dia_value,
            'nombre': dia_nombre,
            'platos': platos
        })
    
    context = {
        'menu': menu,
        'platos_disponibles': platos_disponibles,
        'dias_con_platos': dias_con_platos,
        'dias_semana': MenuSemanalDetalle.DIAS_SEMANA,
    }
    return render(request, 'restaurante/admin/editar_menu.html', context)


@login_required
def agregar_plato_menu(request, menu_id):
    """Agrega un plato al menú"""
    if not request.user.is_staff:
        return JsonResponse({'error': 'No autorizado'}, status=403)
    
    menu = get_object_or_404(MenuSemanal, id=menu_id)
    
    if request.method == 'POST':
        plato_id = request.POST.get('plato_id')
        dia_semana = request.POST.get('dia_semana')
        orden = request.POST.get('orden', 0)
        
        from restaurante.models import Plato
        plato = get_object_or_404(Plato, id=plato_id)
        
        # Crear o actualizar detalle
        detalle, created = MenuSemanalDetalle.objects.get_or_create(
            menu=menu,
            plato=plato,
            dia_semana=dia_semana,
            defaults={'orden': orden}
        )
        
        if created:
            messages.success(request, f'✓ {plato.nombre} agregado al {detalle.get_dia_semana_display()}')
        else:
            messages.info(request, f'El plato ya estaba en el menú')
        
        return redirect('restaurante:editar_menu_admin', menu_id=menu.id)


@login_required
def eliminar_plato_menu(request, detalle_id):
    """Elimina un plato del menú"""
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('clientes:home_cliente')
    
    detalle = get_object_or_404(MenuSemanalDetalle, id=detalle_id)
    menu_id = detalle.menu.id
    
    if request.method == 'POST':
        detalle.delete()
        messages.success(request, '✓ Plato eliminado del menú')
    
    return redirect('restaurante:editar_menu_admin', menu_id=menu_id)


@login_required
def eliminar_menu_admin(request, menu_id):
    """Elimina un menú completo"""
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos.')
        return redirect('clientes:home_cliente')
    
    menu = get_object_or_404(MenuSemanal, id=menu_id)
    
    if request.method == 'POST':
        nombre = menu.nombre
        menu.delete()
        messages.success(request, f'✓ Menú "{nombre}" eliminado')
        return redirect('restaurante:lista_menus_admin')
    
    return redirect('restaurante:lista_menus_admin')