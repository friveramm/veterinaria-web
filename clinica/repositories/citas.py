"""Consultas sobre citas, historial clínico y evaluaciones."""
from django.db.models import Avg
from django.shortcuts import get_object_or_404

from ..models import Cita, Feedback, HorarioLaboral


def citas_del_dia(profesional, dia):
    return Cita.objects.filter(
        profesional=profesional, dia=dia).select_related('mascota', 'sucursal').order_by('hora')


def bloques_de_atencion(profesional, sucursal, dia_semana):
    """Bloques laborales activos del profesional en una sucursal y día de la semana (0 = lunes)."""
    return HorarioLaboral.objects.filter(
        profesional=profesional, sucursal=sucursal, dia_semana=dia_semana, activo=True).order_by('hora_inicio')


def dias_de_atencion(profesional, sucursal):
    """Días de la semana (0 = lunes) en que el profesional atiende en la sucursal."""
    return sorted(set(HorarioLaboral.objects.filter(
        profesional=profesional, sucursal=sucursal, activo=True).values_list('dia_semana', flat=True)))


def horas_ocupadas(profesional, dia):
    """Pares (inicio, fin) de las citas del profesional en el día."""
    return list(Cita.objects.filter(profesional=profesional, dia=dia, hora_fin__isnull=False)
                .values_list('hora', 'hora_fin'))


def obtener_cita_o_404(cita_id):
    return get_object_or_404(
        Cita.objects.select_related('mascota__dueno', 'profesional'), id_cita=cita_id)


def citas_atendidas_de_dueno(dueno):
    return Cita.objects.filter(
        mascota__dueno=dueno, entrada__isnull=False,
    ).select_related('mascota', 'profesional', 'sucursal', 'feedback', 'entrada').order_by('-dia', '-hora')


def proximas_citas_de_dueno(dueno, desde):
    return Cita.objects.filter(
        mascota__dueno=dueno, dia__gte=desde,
    ).select_related('mascota', 'profesional', 'sucursal', 'entrada').prefetch_related(
        'servicios').order_by('dia', 'hora')


def historial_clinico_de(mascota):
    """Citas con ficha clínica escrita, de la más reciente a la más antigua."""
    return Cita.objects.filter(
        mascota=mascota, entrada__isnull=False,
    ).select_related('entrada', 'profesional', 'sucursal').order_by('-dia', '-hora')


def mejores_evaluaciones(cantidad=3):
    """Últimas evaluaciones positivas (4 o 5 estrellas)."""
    return Feedback.objects.filter(
        n_estrellas__gte=4).select_related('cita__mascota__dueno').order_by('-id_feedback')[:cantidad]


def promedio_evaluaciones():
    """Promedio general de estrellas redondeado a 1 decimal (0.0 si no hay evaluaciones)."""
    promedio = Feedback.objects.aggregate(promedio_general=Avg('n_estrellas'))['promedio_general']
    return round(promedio, 1) if promedio else 0.0
