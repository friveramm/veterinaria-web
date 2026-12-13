"""Administración de la agenda laboral de los profesionales."""
from datetime import date, datetime, timedelta
from hashlib import sha256
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from ..models import Cita, HorarioLaboral, Profesional
from .errores import ErrorDeNegocio

MINIMO_MINUTOS_TURNO = 120


def horas_semanales(horarios):
    """Suma las horas (decimales) de todos los bloques horarios indicados."""
    total = 0
    for bloque in horarios:
        inicio = datetime.combine(date.today(), bloque.hora_inicio)
        fin = datetime.combine(date.today(), bloque.hora_fin)
        total += (fin - inicio).total_seconds() / 3600
    return total


def version_de_horarios(horarios):
    datos = sorted((str(h.pk), str(h.sucursal_id), h.dia_semana, h.hora_inicio.isoformat(),
                    h.hora_fin.isoformat(), h.activo) for h in horarios)
    return sha256(repr(datos).encode()).hexdigest()


@transaction.atomic
def agregar_horario(profesional, sucursal_id, dia_semana, hora_inicio, hora_fin):
    Profesional.objects.select_for_update().get(pk=profesional.pk)
    horario = HorarioLaboral(
        profesional=profesional, sucursal_id=sucursal_id, dia_semana=dia_semana,
        hora_inicio=hora_inicio, hora_fin=hora_fin)
    validar_campos_horario(horario)
    validar_cruces_horario(horario, profesional.horarios.select_related('sucursal'))
    horario.save()
    return horario


def editar_horario(profesional, horario_id, sucursal_id, dia_semana, hora_inicio, hora_fin):
    guardar_cambios_horarios(profesional, [{
        'horario_id': str(horario_id), 'sucursal_id': str(sucursal_id), 'dia_semana': str(dia_semana),
        'hora_inicio': hora_inicio, 'hora_fin': hora_fin,
    }])


@transaction.atomic
def guardar_cambios_horarios(profesional, cambios):
    """Valida la agenda resultante antes de aplicar el lote de turnos."""
    Profesional.objects.select_for_update().get(pk=profesional.pk)
    anteriores = {turno.pk: turno for turno in profesional.horarios.select_related('sucursal')}
    if not isinstance(cambios, list) or not 1 <= len(cambios) <= len(anteriores):
        raise ErrorDeNegocio("Selecciona los turnos cuyos cambios quieres guardar.")
    nuevos = {}
    campos = ('horario_id', 'sucursal_id', 'dia_semana', 'hora_inicio', 'hora_fin')
    for cambio in cambios:
        if not isinstance(cambio, dict) or any(not isinstance(cambio.get(campo), str) for campo in campos):
            raise ErrorDeNegocio("Los datos de uno de los turnos no son válidos.")
        try:
            turno_id = UUID(cambio['horario_id'])
            anterior = anteriores[turno_id]
        except (ValueError, KeyError):
            raise ErrorDeNegocio("Uno de los turnos no pertenece a este profesional o ya no existe.")
        if turno_id in nuevos:
            raise ErrorDeNegocio("Un turno aparece más de una vez entre los cambios.")
        nuevo = HorarioLaboral(
            pk=turno_id, profesional=profesional, activo=anterior.activo, sucursal_id=cambio['sucursal_id'],
            dia_semana=cambio['dia_semana'], hora_inicio=cambio['hora_inicio'], hora_fin=cambio['hora_fin'])
        validar_campos_horario(nuevo)
        nuevos[turno_id] = nuevo

    finales = {**anteriores, **nuevos}.values()
    for nuevo in nuevos.values():
        validar_cruces_horario(nuevo, finales)
    validar_cobertura_de_citas(profesional, (anteriores[pk] for pk in nuevos), finales)

    if len(nuevos) == 1:
        next(iter(nuevos.values())).save(force_update=True)
    else:
        # Los turnos no tienen referencias entrantes. Conservan su PK al intercambiar posiciones únicas.
        profesional.horarios.filter(pk__in=nuevos).delete()
        HorarioLaboral.objects.bulk_create(nuevos.values())


def validar_campos_horario(horario):
    if horario.sucursal_id in (None, ''):
        raise ErrorDeNegocio("Selecciona la sucursal del turno.")
    horario.full_clean(validate_unique=False)
    if horario.hora_inicio >= horario.hora_fin:
        raise ErrorDeNegocio("La hora de término debe ser posterior a la hora de inicio.")
    referencia = date.today()
    duracion = datetime.combine(referencia, horario.hora_fin) - datetime.combine(referencia, horario.hora_inicio)
    if duracion < timedelta(minutes=MINIMO_MINUTOS_TURNO):
        raise ErrorDeNegocio("El turno debe durar al menos 2 horas.")


def validar_cruces_horario(horario, turnos):
    for otro in turnos:
        if otro.pk == horario.pk or otro.dia_semana != horario.dia_semana:
            continue
        if horario.activo and otro.activo and otro.hora_inicio < horario.hora_fin and otro.hora_fin > horario.hora_inicio:
            raise ErrorDeNegocio(
                f"Conflictos de agenda: El profesional ya tiene un turno en «{otro.sucursal.descripcion}» "
                f"de {otro.hora_inicio:%H:%M} a {otro.hora_fin:%H:%M}.")
        if otro.hora_inicio == horario.hora_inicio:
            raise ErrorDeNegocio("Ya existe un turno que comienza a esa hora el mismo día.")


def _citas_cubiertas(turnos):
    cobertura = Q(pk__in=[])
    for turno in turnos:
        if turno.activo:
            cobertura |= Q(sucursal_id=turno.sucursal_id, dia__iso_week_day=turno.dia_semana + 1,
                           hora__gte=turno.hora_inicio, hora_fin__lte=turno.hora_fin)
    return cobertura


def validar_cobertura_de_citas(profesional, anteriores, finales):
    ahora = timezone.localtime()
    proximas = Cita.objects.filter(
        Q(dia__gt=ahora.date()) | Q(dia=ahora.date(), hora__gte=ahora.time()),
        _citas_cubiertas(anteriores), profesional=profesional)
    if proximas.exclude(_citas_cubiertas(finales)).exists():
        raise ErrorDeNegocio("El cambio dejaría citas próximas fuera del horario del profesional.")


def _obtener_horario(profesional, horario_id):
    try:
        return HorarioLaboral.objects.get(id_horario=horario_id, profesional=profesional)
    except (HorarioLaboral.DoesNotExist, ValidationError):
        raise ErrorDeNegocio("El turno no existe o ya fue eliminado.")


@transaction.atomic
def quitar_horario(profesional, horario_id):
    Profesional.objects.select_for_update().get(pk=profesional.pk)
    _obtener_horario(profesional, horario_id).delete()
