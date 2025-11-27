# clientes/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist

from .forms import (
    RegistroClienteForm, 
    ClienteProfileForm,
    LoginClienteForm, 
    ActualizarPerfilForm,
    MenuSemanalForm,
    RecargaSaldoForm
)
from .models import Cliente, Cuenta, MenuSemanal


# ----------------------------------------------------------------------
# VISTA PÁGINA PRINCIPAL
# ----------------------------------------------------------------------

def home_view(request):
    """Vista de la página principal"""
    # Obtener platos populares si los hay
    try:
        from restaurante.models import Plato
        platos_populares = Plato.objects.filter(disponible_hoy=True)[:4]
    except:
        platos_populares = []
    
    context = {
        'platos_populares': platos_populares
    }
    return render(request, 'index.html', context)


# ----------------------------------------------------------------------
# AUTENTICACIÓN
# ----------------------------------------------------------------------

from django.contrib.auth import login
from django.contrib import messages
from django.shortcuts import render, redirect
from .forms import RegistroClienteForm   # tu form
from django.contrib.auth.models import User

def registro_cliente(request):
    template_name = 'clientes/registro.html'

    if request.method == 'POST':
        form = RegistroClienteForm(request.POST)

        if form.is_valid():
            # 1) Guardamos el perfil de cliente
            cliente = form.save()   # ModelForm sobre Cliente

            # 2) Obtenemos el usuario asociado
            #    AJUSTA "user" al nombre real del campo OneToOne en tu modelo Cliente
            usuario = cliente.user  

            # 3) Hacemos login con el User de Django, no con Cliente
            login(
                request,
                usuario,
                backend='django.contrib.auth.backends.ModelBackend'
            )

            messages.success(request, "Cuenta creada correctamente. ¡Bienvenido!")
            return redirect('clientes:dashboard_cliente')
        else:
            messages.error(request, "Error al crear la cuenta. Revisa los datos ingresados.")
    else:
        form = RegistroClienteForm()

    return render(request, template_name, {'form': form})

# clientes/views.py
# usuarios/views.py o clientes/views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.urls import reverse

from sabor.roles import get_user_role
from .forms import LoginClienteForm  # o tu AuthenticationForm personalizado


def login_view(request):
    if request.method == "POST":
        form = LoginClienteForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)

            role = get_user_role(user)

            # Redirección según rol
            if role == "cliente":
                return redirect("clientes:dashboard_cliente")  # ajústalo a tu URL real
            elif role == "proveedor":
                return redirect("proveedores:dashboard_proveedor")
            elif role == "repartidor":
                return redirect("repartidores:panel_repartidor")
            elif role == "admin":
                return redirect("panel_admin:dashboard")  # o admin:index
            else:
                messages.error(request, "Tu usuario no tiene un rol asignado.")
                return redirect("clientes:login_cliente")
        else:
            messages.error(request, "Credenciales inválidas. Revisa tus datos.")
    else:
        form = LoginClienteForm(request)

    return render(request, "clientes/login.html", {"form": form})


def logout_view(request):
    """Vista para cerrar sesión"""
    if request.user.is_authenticated:
        nombre = request.user.first_name or 'Usuario'
        logout(request)
        messages.success(request, f'Hasta pronto, {nombre}. Sesión cerrada.')
    return redirect('clientes:home_cliente')

def password_reset_view(request):
    """Vista para solicitar restablecimiento de contraseña"""
    from django.contrib.auth.views import PasswordResetView
    class CustomPasswordResetView(PasswordResetView):
        template_name = 'clientes/password_reset.html'
        email_template_name = 'clientes/password_reset_email.html'
        subject_template_name = 'clientes/password_reset_subject.txt'
        success_url = '/clientes/login.html'  # Redirigir al login después de enviar el email

    view = CustomPasswordResetView.as_view()
    return view(request)


# ----------------------------------------------------------------------
# PERFIL DEL CLIENTE
# ----------------------------------------------------------------------

@login_required
def perfil_view(request):
    """
    Vista del perfil del usuario con opción de editar
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil de cliente.')
        return redirect('clientes:home_cliente')
    
    if request.method == 'POST':
        form = ActualizarPerfilForm(
            request.POST,
            instance=cliente,
            user=request.user
        )
        
        if form.is_valid():
            form.save()
            messages.success(request, 'Perfil actualizado correctamente')
            return redirect('clientes:perfil_cliente')
        else:
            messages.error(request, 'Por favor corrige los errores')
    else:
        form = ActualizarPerfilForm(
            instance=cliente,
            user=request.user
        )
    
    context = {
        'cliente': cliente,
        'form': form
    }
    return render(request, 'clientes/perfil.html', context)


# ----------------------------------------------------------------------
# CUENTA Y SALDO
# ----------------------------------------------------------------------

@login_required
def cuenta_view(request):
    """
    Vista del estado de cuenta y saldo del usuario
    """
    try:
        cliente = request.user.cliente_perfil
        cuenta = cliente.cuenta
        
        # Calcular consumo del mes actual
        try:
            from pedidos.models import Pedido
            from django.db.models import Sum
            
            consumo_mes = Pedido.objects.filter(
                cliente=cliente,
                fecha__month=timezone.now().month,
                fecha__year=timezone.now().year,
                estado='entregado'
            ).aggregate(
                total=Sum('total')
            )['total'] or 0
            
            total_pedidos = Pedido.objects.filter(cliente=cliente).count()
            
            pedidos_recientes = Pedido.objects.filter(
                cliente=cliente
            ).order_by('-fecha')[:5]
            
        except:
            consumo_mes = 0
            total_pedidos = 0
            pedidos_recientes = []
        
        # Calcular porcentaje de uso
        limite_mensual = 100000
        porcentaje_uso = min(
            (float(consumo_mes) / limite_mensual * 100) if limite_mensual > 0 else 0,
            100
        )
        
        context = {
            'cliente': cliente,
            'cuenta': cuenta,
            'saldo_disponible': cuenta.saldo_disponible if cuenta else 0,
            'consumo_mes': consumo_mes,
            'porcentaje_uso': porcentaje_uso,
            'total_pedidos': total_pedidos,
            'pedidos_recientes': pedidos_recientes,
            # ✅ CAMBIAR ESTO - usar campo que SÍ existe
            'ultima_recarga': getattr(cuenta, 'fecha_ultima_recarga', None) if cuenta else None
            # O simplemente usar None si no tienes el campo:
            # 'ultima_recarga': None
        }
        
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil.')
        return redirect('home_cliente')
    
    return render(request, 'clientes/cuenta.html', context)


# ----------------------------------------------------------------------
# MENÚ SEMANAL
# ----------------------------------------------------------------------

@login_required
def menu_semanal_view(request):
    """
    Vista para configurar el menú semanal del cliente
    """
    try:
        cliente = request.user.cliente_perfil
        
        # Obtener o crear configuración de menú
        menu_config, created = MenuSemanal.objects.get_or_create(
            cliente=cliente
        )
        
        if request.method == 'POST':
            form = MenuSemanalForm(
                request.POST,
                instance=menu_config,
                cliente=cliente
            )
            
            if form.is_valid():
                form.save()
                messages.success(request, 'Menú semanal actualizado correctamente')
                return redirect('menu_semanal_cliente')
            else:
                messages.error(request, 'Error al guardar la configuración')
        else:
            form = MenuSemanalForm(
                instance=menu_config,
                cliente=cliente
            )
        
        # Obtener platos disponibles
        try:
            from restaurante.models import Plato
            platos_disponibles = Plato.objects.filter(disponible_hoy=True)
        except:
            platos_disponibles = []
        
        context = {
            'form': form,
            'menu_config': menu_config,
            'platos_disponibles': platos_disponibles
        }
        
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil.')
        return redirect('clientes:home_cliente')
    
    return render(request, 'clientes/menu_semanal.html', context)


# ----------------------------------------------------------------------
# ADMINISTRACIÓN (Solo staff)
# ----------------------------------------------------------------------

@login_required
def recargar_saldo_view(request, cliente_id):
    """
    Vista para que el administrador recargue saldo a un cliente
    Solo accesible por staff
    """
    if not request.user.is_staff:
        messages.error(request, 'No tienes permisos para esta acción')
        return redirect('clientes:home_cliente')
    
    cliente = get_object_or_404(Cliente, id=cliente_id)
    
    if request.method == 'POST':
        form = RecargaSaldoForm(request.POST)
        
        if form.is_valid():
            monto = form.cleaned_data['monto']
            comentario = form.cleaned_data.get('comentario', '')
            
            # Recargar saldo
            if cliente.cuenta:
                cliente.cuenta.recargar_saldo(monto)
                
                messages.success(
                    request,
                    f'Se recargaron ${monto} a la cuenta de {cliente.user.get_full_name()}'
                )
                
                # Aquí podrías registrar la transacción en un modelo de historial
                
                return redirect('clientes:perfil_clientes')  # o donde corresponda
            else:
                messages.error(request, 'El cliente no tiene cuenta asociada')
        else:
            messages.error(request, 'Formulario inválido')
    else:
        form = RecargaSaldoForm()
    
    context = {
        'form': form,
        'cliente': cliente
    }
    return render(request, 'clientes/recargar_saldo.html', context)


@login_required
def dashboard_cliente(request):
    """
    Dashboard principal del cliente
    """
    try:
        cliente = request.user.cliente_perfil
    except Cliente.DoesNotExist:
        messages.error(request, 'No se encontró tu perfil de cliente.')
        return redirect('clientes:registro_cliente')
    
    # Obtener datos para el dashboard
    context = {
        'cliente': cliente,
        'total_pedidos': 0,  # Ajustar cuando tengas el modelo Pedido
        'pedidos_pendientes': 0,
        'platos_favoritos': 0,
        'pedidos_recientes': [],
        'pedidos_mes': 0,
        'consumo_mes': 0,
        'ultimo_pedido': None,
    }
    
    return render(request, 'clientes/dashboard.html', context)

@login_required
def completar_perfil(request):
    """
    Permite a un usuario autenticado crear o actualizar su perfil de Cliente.
    """
    try:
        # Intenta obtener el perfil existente (si ya ha sido creado)
        # El related_name es 'cliente_perfil' según su modelo
        cliente_instance = request.user.cliente_perfil 
    except ObjectDoesNotExist:
        # Si no existe, usamos None para que el formulario sepa que es una instancia nueva
        cliente_instance = None 

    # Manejar la solicitud POST (envío del formulario)
    if request.method == 'POST':
        # Pasar la instancia existente (o None) y los datos POST al formulario
        form = ClienteProfileForm(request.POST, instance=cliente_instance)
        
        if form.is_valid():
            # No guardamos directamente, usamos commit=False para poder añadir el User
            nuevo_perfil = form.save(commit=False)
            
            # Asignar el usuario actual al perfil
            nuevo_perfil.user = request.user
            
            # Guardar el perfil (ya sea creando uno nuevo o actualizando el existente)
            nuevo_perfil.save()
            
            messages.success(request, '¡Perfil de cliente completado exitosamente! Ya puedes realizar pedidos.')
            
            # Redirigir al dashboard o a la vista de perfil
            return redirect('clientes:dashboard_cliente')
        else:
            # Si la validación falla (ej. RUT ya existe)
            messages.error(request, 'Hubo errores en el formulario. Por favor, revísalos.')
    else:
        # Manejar la solicitud GET (mostrar el formulario)
        # Pasar la instancia existente para precargar los datos si ya existen
        form = ClienteProfileForm(instance=cliente_instance)
    
    context = {
        'form': form,
        'creando_perfil': cliente_instance is None # Usado en la plantilla para cambiar el título
    }
    
    return render(request, 'clientes/completar_perfil.html', context)