"""Validación de entradas en el servidor, previa a escribir en la base de datos."""
from django.core.validators import EmailValidator

from .errores import ErrorDeNegocio


def validar_correo(correo):
    correo = (correo or '').strip()
    EmailValidator(message='Ingresa un correo electrónico válido.', allowlist=[])(correo)
    return correo


def validar_longitudes(modelo, **valores):
    """Verifica que cada texto respete el `max_length` del campo del modelo.

    Evita que un valor demasiado largo llegue a PostgreSQL y provoque un error 500. Los campos sin
    `max_length` (ej: TextField) se ignoran.
    """
    for nombre, valor in valores.items():
        campo = modelo._meta.get_field(nombre)
        maximo = getattr(campo, 'max_length', None)
        if maximo and valor is not None and len(str(valor)) > maximo:
            raise ErrorDeNegocio(
                f"El campo '{campo.verbose_name}' es demasiado largo (máximo {maximo} caracteres).")
