"""Reserva de citas por parte de los clientes."""
import datetime

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from ..models import Cita, DetalleCita, Mascota, Profesional, Servicio, Sucursal
from .correlativos import CLAVE_CITAS, siguiente_correlativo
from .errores import ErrorDeNegocio


def validar_momento_futuro(dia, hora, ahora=None):
    """Lanza ErrorDeNegocio si la fecha y hora son inválidas o ya pasaron (zona horaria del proyecto)."""
    ahora = ahora or timezone.localtime()
    try:
        fecha = dia if isinstance(dia, datetime.date) else datetime.date.fromisoformat(str(dia))
        momento = hora if isinstance(hora, datetime.time) else datetime.time.fromisoformat(str(hora))
    except ValueError:
        raise ErrorDeNegocio("La fecha u hora ingresada no es válida.")
    if datetime.datetime.combine(fecha, momento, tzinfo=ahora.tzinfo) <= ahora:
        raise ErrorDeNegocio("No puedes agendar una cita en una fecha u hora que ya pasó. Elige un horario futuro.")


def agendar_cita(*, dueno, mascota_id, sucursal_id, servicio_id, profesional_id, dia, hora, ahora=None):
    """Crea la cita y su detalle de forma atómica.

    La mascota debe pertenecer al dueño. Las reglas de horario y de servicio las validan
    `Cita.clean` y `DetalleCita.clean` (ValidationError).
    """
    validar_momento_futuro(dia, hora, ahora)
    with transaction.atomic():
        mascota = get_object_or_404(Mascota, id_mascota=mascota_id, dueno=dueno)
        sucursal = Sucursal.objects.get(id_sucursal=sucursal_id)
        profesional = Profesional.objects.select_for_update().get(id_profesional=profesional_id)
        servicio = Servicio.objects.get(id_servicio=servicio_id)

        cita = Cita(
            n_cita=siguiente_correlativo(Cita, 'n_cita', CLAVE_CITAS),
            mascota=mascota, profesional=profesional, sucursal=sucursal,
            dia=dia, hora=hora,
            duracion_minutos=servicio.duracion_minutos,
            monto_total=servicio.monto, divisa=servicio.divisa)
        cita.full_clean()
        cita.save()

        detalle = DetalleCita(cita=cita, servicio=servicio, monto_total=servicio.monto)
        detalle.full_clean()
        detalle.save()
    return cita
