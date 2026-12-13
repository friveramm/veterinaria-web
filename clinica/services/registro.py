"""Alta de clientes (usuario de acceso + ficha de dueño)."""
from django.contrib.auth.models import User
from django.db import transaction

from ..models import Dueno
from ..repositories.personas import correo_en_uso, rut_dueno_en_uso, username_en_uso
from ..utils.nombres import construir_nombres
from ..utils.rut import validar_rut
from .entradas import validar_correo, validar_longitudes
from .errores import ErrorDeNegocio


def registrar_cliente(*, rut, username, email, password, direccion, fono,
                      primer_nombre, segundo_nombre, primer_apellido, segundo_apellido):
    """Crea el usuario y el dueño en una sola transacción. Lanza ErrorDeNegocio si no se puede."""
    if not validar_rut(rut):
        raise ErrorDeNegocio("El RUT ingresado no es válido.")

    if not primer_nombre.strip() or not primer_apellido.strip():
        raise ErrorDeNegocio("Error de seguridad: El primer nombre y el primer apellido son obligatorios.")

    first_name, last_name, nombre_completo = construir_nombres(
        primer_nombre, segundo_nombre, primer_apellido, segundo_apellido)

    email = validar_correo(email)
    validar_longitudes(User, username=username, email=email)
    validar_longitudes(Dueno, nombre=nombre_completo, direccion=direccion, correo=email, fono=fono)

    with transaction.atomic():
        if username_en_uso(username):
            raise ErrorDeNegocio("El nombre de usuario ya está en uso. Elige otro.")
        if correo_en_uso(email):
            raise ErrorDeNegocio("Este correo electrónico ya está registrado en el sistema.")
        if rut_dueno_en_uso(rut):
            raise ErrorDeNegocio(
                "Este RUT ya se encuentra registrado. Si olvidaste tu contraseña, contacta a la clínica.")

        user = User.objects.create_user(
            username=username, email=email, password=password,
            first_name=first_name, last_name=last_name)
        return Dueno.objects.create(
            user=user, rut=rut, nombre=nombre_completo,
            direccion=direccion, correo=email, fono=fono)
