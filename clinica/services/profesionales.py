"""Administración del personal: datos, turnos y desvinculación."""
from datetime import date, datetime

from django.contrib.auth.models import User
from django.db import transaction

from ..models import HorarioLaboral, Profesional
from ..utils.nombres import construir_nombres
from ..utils.rut import validar_rut
from .entradas import validar_longitudes
from .errores import ErrorDeNegocio


def horas_semanales(horarios):
    """Suma las horas (decimales) de todos los bloques horarios indicados."""
    total = 0
    for bloque in horarios:
        inicio = datetime.combine(date.today(), bloque.hora_inicio)
        fin = datetime.combine(date.today(), bloque.hora_fin)
        total += (fin - inicio).total_seconds() / 3600
    return total


def guardar_profesional(*, profesional, rut, primer_nombre, segundo_nombre, primer_apellido,
                        segundo_apellido, cargo_id, sucursal_id, servicios_ids,
                        username=None, password=None, email=None):
    """Crea (si `profesional` es None) o actualiza un profesional y su usuario. Devuelve (profesional, creado)."""
    if not validar_rut(rut):
        raise ErrorDeNegocio(
            "Error de validación: El RUT ingresado no es matemáticamente válido (Dígito verificador incorrecto).")

    first_name, last_name, nombre_completo = construir_nombres(
        primer_nombre, segundo_nombre, primer_apellido, segundo_apellido)

    validar_longitudes(Profesional, nombre=nombre_completo)
    if profesional is None:
        validar_longitudes(User, username=username, email=email)

    with transaction.atomic():
        creado = profesional is None
        if creado:
            user = User.objects.create_user(
                username=username, password=password, email=email,
                first_name=first_name, last_name=last_name)
            profesional = Profesional.objects.create(
                user=user, rut=rut, nombre=nombre_completo, cargo_id=cargo_id, sucursal_id=sucursal_id)
        else:
            profesional.rut = rut
            profesional.nombre = nombre_completo
            profesional.cargo_id = cargo_id
            profesional.sucursal_id = sucursal_id
            profesional.save()
            profesional.user.first_name = first_name
            profesional.user.last_name = last_name
            profesional.user.save()
        profesional.servicios.set(servicios_ids)
    return profesional, creado


def agregar_horario(profesional, sucursal_id, dia_semana, hora_inicio, hora_fin):
    """Agrega un turno semanal. Lanza ErrorDeNegocio si se solapa con otro turno activo."""
    choque = HorarioLaboral.objects.filter(
        profesional=profesional, dia_semana=dia_semana,
        hora_inicio__lt=hora_fin, hora_fin__gt=hora_inicio, activo=True,
    ).select_related('sucursal').first()
    if choque:
        raise ErrorDeNegocio(
            f"Conflictos de agenda: El profesional ya tiene asignado un turno el mismo día en "
            f"'{choque.sucursal.descripcion}' dentro del rango solicitado ({choque.hora_inicio} a {choque.hora_fin}).")
    return HorarioLaboral.objects.create(
        profesional=profesional, sucursal_id=sucursal_id, dia_semana=dia_semana,
        hora_inicio=hora_inicio, hora_fin=hora_fin)


def quitar_horario(profesional, horario_id):
    try:
        HorarioLaboral.objects.get(id_horario=horario_id, profesional=profesional).delete()
    except HorarioLaboral.DoesNotExist:
        raise ErrorDeNegocio("El turno no existe o ya fue eliminado.")


def dar_de_baja(profesional):
    """Revoca el acceso y borra la agenda, conservando el historial médico por razones legales."""
    with transaction.atomic():
        profesional.user.is_active = False
        profesional.user.save()
        HorarioLaboral.objects.filter(profesional=profesional).delete()
