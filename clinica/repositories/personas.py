"""Consultas sobre profesionales, dueños y cuentas de usuario."""
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404

from ..models import Dueno, HorarioLaboral, Profesional
from ..utils.rut import limpiar_rut


def username_en_uso(username):
    return User.objects.filter(username__iexact=username).exists()


def correo_en_uso(correo):
    return (User.objects.filter(email__iexact=correo).exists()
            or Dueno.objects.filter(correo__iexact=correo).exists())


def rut_dueno_en_uso(rut):
    return Dueno.objects.filter(rut=limpiar_rut(rut)).exists()


def profesional_con_rut(rut, excluir_id=None):
    """Devuelve el profesional que ya usa el RUT (o None), omitiendo `excluir_id` si se indica."""
    consulta = Profesional.objects.filter(rut=limpiar_rut(rut))
    if excluir_id:
        consulta = consulta.exclude(id_profesional=excluir_id)
    return consulta.first()


def obtener_profesional_o_404(profesional_id):
    return get_object_or_404(
        Profesional.objects.select_related('user', 'cargo', 'sucursal'), id_profesional=profesional_id)


def horarios_de_profesional(profesional):
    return HorarioLaboral.objects.filter(
        profesional=profesional).select_related('sucursal').order_by('dia_semana', 'hora_inicio')


def profesionales_activos_por_servicio(servicio_id, sucursal_id):
    """Profesionales de la sucursal capacitados para el servicio y con acceso vigente."""
    return Profesional.objects.filter(
        servicios__id_servicio=servicio_id, sucursal_id=sucursal_id, user__is_active=True,
    ).select_related('cargo')


def buscar_duenos_por_rut(rut_limpio, limite=5):
    return Dueno.objects.filter(rut__icontains=rut_limpio)[:limite]


def obtener_dueno_por_rut(rut_limpio):
    """Devuelve el dueño o lanza Dueno.DoesNotExist."""
    return Dueno.objects.get(rut=rut_limpio)
