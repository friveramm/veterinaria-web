"""Administración del personal: datos, turnos y desvinculación."""
from django.contrib.auth.models import User
from django.db import transaction

from ..models import HorarioLaboral, Profesional
from ..utils.nombres import construir_nombres
from ..utils.rut import validar_rut
from .entradas import validar_correo, validar_longitudes
from .errores import ErrorDeNegocio
from .horarios import agregar_horario, editar_horario, guardar_cambios_horarios, horas_semanales, quitar_horario


def guardar_profesional(*, profesional, rut, primer_nombre, segundo_nombre, primer_apellido,
                        segundo_apellido, cargo_id, sucursal_id, servicios_ids,
                        username=None, password=None, email=None):
    """Crea (si `profesional` es None) o actualiza un profesional y su usuario. Devuelve (profesional, creado)."""
    if profesional is None and not validar_rut(rut):
        raise ErrorDeNegocio(
            "Error de validación: El RUT ingresado no es matemáticamente válido (Dígito verificador incorrecto).")
    if not primer_nombre.strip() or not primer_apellido.strip():
        raise ErrorDeNegocio("Ingresa el primer nombre y el primer apellido del profesional.")

    first_name, last_name, nombre_completo = construir_nombres(
        primer_nombre, segundo_nombre, primer_apellido, segundo_apellido)

    validar_longitudes(Profesional, nombre=nombre_completo)
    if profesional is None:
        if not username or not username.strip() or not password:
            raise ErrorDeNegocio("Ingresa el usuario y la contraseña del profesional.")
        email = validar_correo(email)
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
            profesional.nombre = nombre_completo
            profesional.cargo_id = cargo_id
            profesional.sucursal_id = sucursal_id
            profesional.save(update_fields=['nombre', 'cargo', 'sucursal'])
            profesional.user.first_name = first_name
            profesional.user.last_name = last_name
            profesional.user.save()
        profesional.servicios.set(servicios_ids)
    return profesional, creado


def dar_de_baja(profesional):
    """Revoca el acceso y borra la agenda, conservando el historial médico por razones legales."""
    with transaction.atomic():
        profesional.user.is_active = False
        profesional.user.save()
        HorarioLaboral.objects.filter(profesional=profesional).delete()
