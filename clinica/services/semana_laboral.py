"""Configuración de toda la semana laboral en una transacción."""
from uuid import UUID

from django.db import transaction

from ..models import HorarioLaboral, Profesional
from .errores import ErrorDeNegocio
from .horarios import validar_campos_horario, validar_cobertura_de_citas, validar_cruces_horario, version_de_horarios


@transaction.atomic
def guardar_semana_laboral(profesional, dias, version):
    Profesional.objects.select_for_update().get(pk=profesional.pk)
    anteriores = {turno.pk: turno for turno in profesional.horarios.select_related('sucursal')}
    if version_de_horarios(anteriores.values()) != version:
        raise ErrorDeNegocio("El cronograma cambió en otra sesión. Recarga la ficha antes de guardar.")

    activos = _turnos_activos(profesional, dias, anteriores)
    for turno in activos.values():
        validar_cruces_horario(turno, activos.values())
    validar_cobertura_de_citas(profesional, anteriores.values(), activos.values())

    claves_activas = {(turno.dia_semana, turno.hora_inicio) for turno in activos.values()}
    inactivos = []
    for turno in anteriores.values():
        if turno.pk not in activos and (turno.dia_semana, turno.hora_inicio) not in claves_activas:
            turno.activo = False
            inactivos.append(turno)

    # Los turnos no son referenciados por las citas y conservan su PK al reordenarlos.
    profesional.horarios.all().delete()
    HorarioLaboral.objects.bulk_create([*activos.values(), *inactivos])


def _turnos_activos(profesional, dias, anteriores):
    nombres = dict(HorarioLaboral.DIAS_SEMANA)
    if not isinstance(dias, list) or len(dias) != len(nombres):
        raise ErrorDeNegocio("Configura los siete días de la semana.")

    procesados = set()
    turnos = {}
    for datos_dia in dias:
        if not isinstance(datos_dia, dict):
            raise ErrorDeNegocio("La configuración del día no es válida.")
        numero = datos_dia.get('dia')
        atiende = datos_dia.get('atiende')
        if type(numero) is not int or numero not in nombres or numero in procesados or type(atiende) is not bool:
            raise ErrorDeNegocio("Cada día debe indicar una sola vez si el profesional atiende.")
        procesados.add(numero)
        if not atiende:
            continue

        bloques = datos_dia.get('turnos')
        if not isinstance(bloques, list) or not bloques:
            raise ErrorDeNegocio(f"Ingresa al menos un turno para el {nombres[numero].lower()}.")
        for bloque in bloques:
            nuevo = _construir_turno(profesional, numero, bloque, anteriores)
            if nuevo.pk in turnos:
                raise ErrorDeNegocio("Un turno aparece más de una vez en la semana.")
            turnos[nuevo.pk] = nuevo

    return turnos


def _construir_turno(profesional, dia, bloque, anteriores):
    campos = ('id', 'sucursal_id', 'hora_inicio', 'hora_fin')
    if not isinstance(bloque, dict) or any(not isinstance(bloque.get(campo), str) for campo in campos):
        raise ErrorDeNegocio("Completa la sucursal y las horas del turno.")

    turno = HorarioLaboral(profesional=profesional, dia_semana=dia, sucursal_id=bloque['sucursal_id'],
                           hora_inicio=bloque['hora_inicio'], hora_fin=bloque['hora_fin'], activo=True)
    if bloque['id']:
        try:
            turno.pk = UUID(bloque['id'])
        except ValueError:
            raise ErrorDeNegocio("El identificador del turno no es válido.")
        if turno.pk not in anteriores:
            raise ErrorDeNegocio("Uno de los turnos no pertenece a este profesional o ya no existe.")
    validar_campos_horario(turno)
    return turno
