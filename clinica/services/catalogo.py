"""Mantenimiento del catálogo de cargos y servicios por parte de la jefatura."""
from django.db import transaction

from ..models import Cargo, Servicio
from .correlativos import CLAVE_SERVICIOS, siguiente_correlativo
from .entradas import validar_longitudes


def crear_cargo(descripcion):
    """Crea el cargo salvo que exista (sin distinguir mayúsculas). Devuelve (descripcion, creado)."""
    descripcion = descripcion.strip()
    validar_longitudes(Cargo, descripcion=descripcion)
    if Cargo.objects.filter(descripcion__iexact=descripcion).exists():
        return descripcion, False
    Cargo.objects.create(descripcion=descripcion)
    return descripcion, True


def crear_servicio(descripcion, monto, duracion):
    """Crea el servicio con el siguiente código correlativo (desde 100). Devuelve (descripcion, creado)."""
    descripcion = descripcion.strip()
    validar_longitudes(Servicio, descripcion=descripcion)
    if Servicio.objects.filter(descripcion__iexact=descripcion).exists():
        return descripcion, False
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
