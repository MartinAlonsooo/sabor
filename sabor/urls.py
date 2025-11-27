"""
URL configuration for sabor project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

# sabor/urls.py (URLs principales del proyecto)
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import TemplateView

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # Página de inicio
    path('', TemplateView.as_view(template_name='index.html'), name='index'),
    
    
    # Apps del proyecto
    path('clientes/', include('clientes.urls')),
    path('pedidos/', include('pedidos.urls')),
    path('proveedores/', include('proveedores.urls')),
    path('repartidores/', include('repartidores.urls')),
    path('panel-admin/', include('panel_admin.urls')),
    path('restaurante/', include(('restaurante.urls', 'restaurante'), namespace='restaurante')),
]

# Configuración para servir archivos media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    
