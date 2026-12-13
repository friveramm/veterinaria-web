"""Horas de inicio libres de un profesional, para que el cliente no tenga que adivinarlas."""
import datetime

from django.utils import timezone

from ..models import Profesional, Servicio, Sucursal
from ..repositories import citas

PASO_MINUTOS = 15  # los bloques de atención se ofrecen cada 15 minutos


def _combinar(dia, hora):
    return datetime.datetime.combine(dia, hora)


def horas_disponibles(*, profesional_id, sucursal_id, servicio_id, dia, ahora=None):
    """Horas de inicio ("HH:MM") en que cabe el servicio sin salirse del horario ni chocar con otra cita.

    Aplica las mismas reglas que `Cita.clean`. Lanza ObjectDoesNotExist si algún identificador no existe
    y ValueError si la fecha no es válida.
    """
    ahora = (ahora or timezone.localtime()).replace(tzinfo=None)
    dia = dia if isinstance(dia, datetime.date) else datetime.date.fromisoformat(str(dia))
    profesional = Profesional.objects.get(id_profesional=profesional_id)
    sucursal = Sucursal.objects.get(id_sucursal=sucursal_id)
    servicio = Servicio.objects.get(id_servicio=servicio_id)

    if dia < ahora.date():
        return []
    if not (profesional.servicios.filter(pk=servicio.pk).exists() and sucursal.servicios.filter(pk=servicio.pk).exists()):
        return []

    duracion = datetime.timedelta(minutes=servicio.duracion_minutos)
    ocupadas = [(_combinar(dia, ini), _combinar(dia, fin)) for ini, fin in citas.horas_ocupadas(profesional, dia)]
    horas = set()
    for bloque in citas.bloques_de_atencion(profesional, sucursal, dia.weekday()):
        inicio, limite = _combinar(dia, bloque.hora_inicio), _combinar(dia, bloque.hora_fin)
        while inicio + duracion <= limite:
            fin = inicio + duracion
            libre = all(not (ini < fin and f > inicio) for ini, f in ocupadas)
            if inicio > ahora and libre:
                horas.add(inicio.strftime('%H:%M'))
            inicio += datetime.timedelta(minutes=PASO_MINUTOS)
    return sorted(horas)


def dias_de_atencion(*, profesional_id, sucursal_id):
    """Días de la semana (0 = lunes) en que el profesional atiende en la sucursal."""
    return citas.dias_de_atencion(
        Profesional.objects.get(id_profesional=profesional_id), Sucursal.objects.get(id_sucursal=sucursal_id))
