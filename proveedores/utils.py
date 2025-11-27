# proveedores/utils.py
from django.contrib.auth.models import User
from django.db import transaction
from django.utils.crypto import get_random_string
import logging

from .models import Proveedor, ProveedorRegistro

logger = logging.getLogger(__name__)


@transaction.atomic
def transferir_a_proveedor(registro: ProveedorRegistro) -> Proveedor:
    """
    Convierte una solicitud (ProveedorRegistro) en un Proveedor activo.
    Crea el Usuario Django con la contraseña entregada en la solicitud.
    """

    # --- Validaciones previas ---
    if registro.aprobado:
        raise Exception("Esta solicitud ya había sido aprobada.")

    if Proveedor.objects.filter(rut_empresa=registro.rut_empresa).exists():
        raise Exception("Ya existe un proveedor activo con este RUT.")

    if Proveedor.objects.filter(email_contacto=registro.email_contacto).exists():
        raise Exception("Este correo ya está asociado a un proveedor activo.")

    # --- Crear username basado en el RUT ---
    username = registro.rut_empresa.replace(".", "").replace("-", "")

    # Si ya existe el username, generamos uno aleatorio
    if User.objects.filter(username=username).exists():
        username = f"{username}_{get_random_string(4)}"

    # --- Crear usuario Django ---
    user = User.objects.create_user(
        username=username,
        password=registro.clave,
        email=registro.email_contacto,
        first_name=registro.contacto_principal,
    )

    # --- Crear proveedor definitivo ---
    proveedor = Proveedor.objects.create(
        user=user,
        nombre_empresa=registro.nombre_empresa,
        rut_empresa=registro.rut_empresa,
        contacto_principal=registro.contacto_principal,
        email_contacto=registro.email_contacto,
        telefono=registro.telefono,
        direccion=registro.direccion,
        tipo=registro.tipo,
        activo=True
    )

    # --- Marcar solicitud como aprobada ---
    registro.aprobado = True
    registro.save(update_fields=["aprobado"])

    logger.info(f"Proveedor creado correctamente: {proveedor.nombre_empresa}")

    return proveedor
