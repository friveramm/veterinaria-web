"""Métricas de negocio del dashboard de jefatura."""
import calendar

from django.db.models import Count, Sum

from ..models import Cita, Profesional, Sucursal


def metricas_dashboard(hoy):
    """Calcula las agregaciones del mes de `hoy` directamente en la base de datos."""
    primer_dia = hoy.replace(day=1)
    ultimo_dia = hoy.replace(day=calendar.monthrange(hoy.year, hoy.month)[1])

    # Solo suma las citas cuya ficha clínica ya fue guardada por el veterinario.
    recaudacion_mes = Cita.objects.filter(
        dia__gte=primer_dia, dia__lte=ultimo_dia, entrada__isnull=False,
    ).aggregate(total=Sum('monto_total'))['total'] or 0

    return {
        'recaudacion_mes': recaudacion_mes,
        'metricas_sucursales': Sucursal.objects.annotate(num_citas=Count('citas')).order_by('-num_citas'),
        'ranking_profesionales': Profesional.objects.annotate(
            num_citas=Count('citas')).select_related('cargo').order_by('-num_citas'),
    }
