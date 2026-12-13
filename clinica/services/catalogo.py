"""Mantenimiento del catálogo de cargos y servicios por parte de la jefatura."""
from django.db import transaction

from ..models import Cargo, Servicio
from .correlativos import CLAVE_SERVICIOS, siguiente_correlativo
from .entradas import validar_longitudes
from .errores import ErrorDeNegocio

MINIMO_LETRAS_NOMBRE = 5
MONTO_MINIMO_SERVICIO = 4990
DURACION_MINIMA_SERVICIO = 10


def _validar_nombre(modelo, descripcion):
    descripcion = (descripcion or '').strip()
    if sum(letra.isalpha() for letra in descripcion) < MINIMO_LETRAS_NOMBRE:
        raise ErrorDeNegocio(f"El nombre debe tener al menos {MINIMO_LETRAS_NOMBRE} letras.")
    validar_longitudes(modelo, descripcion=descripcion)
    return descripcion


def _entero_con_minimo(valor, minimo, mensaje):
    try:
        entero = int(str(valor))
    except ValueError:
        raise ErrorDeNegocio(mensaje)
    if entero < minimo:
        raise ErrorDeNegocio(mensaje)
    return entero


def crear_cargo(descripcion):
    """Crea el cargo salvo que exista (sin distinguir mayúsculas). Devuelve (descripcion, creado)."""
    descripcion = _validar_nombre(Cargo, descripcion)
    if Cargo.objects.filter(descripcion__iexact=descripcion).exists():
        return descripcion, False
    Cargo.objects.create(descripcion=descripcion)
    return descripcion, True


def crear_servicio(descripcion, monto, duracion):
    """Crea el servicio con el siguiente código correlativo (desde 100). Devuelve (descripcion, creado)."""
    descripcion = _validar_nombre(Servicio, descripcion)
    if Servicio.objects.filter(descripcion__iexact=descripcion).exists():
        return descripcion, False
    minimo_clp = f'{MONTO_MINIMO_SERVICIO:,}'.replace(',', '.')
    monto = _entero_con_minimo(monto, MONTO_MINIMO_SERVICIO, f"Ingresa un valor entero de al menos ${minimo_clp} CLP.")
    duracion = _entero_con_minimo(duracion, DURACION_MINIMA_SERVICIO,
                                 f"Ingresa una duración de al menos {DURACION_MINIMA_SERVICIO} minutos enteros.")
    Servicio._meta.get_field('monto').run_validators(monto)
    Servicio._meta.get_field('duracion_minutos').run_validators(duracion)
    with transaction.atomic():
        Servicio.objects.create(
            n_servicio=siguiente_correlativo(Servicio, 'n_servicio', CLAVE_SERVICIOS, inicio=100),
            descripcion=descripcion, monto=monto, duracion_minutos=duracion)
    return descripcion, True


def eliminar_servicio(servicio_id):
    """Elimina el servicio y devuelve su nombre. Puede lanzar ProtectedError si tiene historial."""
    servicio = Servicio.objects.get(id_servicio=servicio_id)
    nombre = servicio.descripcion
    servicio.delete()
    return nombre
