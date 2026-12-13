"""Endpoint JSON con las horas libres de un profesional (pantalla de agendamiento)."""
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import JsonResponse

from ..decorators import dueno_required, limitar_peticiones
from ..services import disponibilidad
from .api import _error_interno


@login_required
@dueno_required
@limitar_peticiones('horas_disponibles', maximo=120, ventana=60, json=True)
def api_horas_disponibles(request):
    """Horas libres y días de atención.

    Uso: /api/horas-disponibles/?profesional_id=UUID&sucursal_id=UUID&servicio_id=UUID&dia=AAAA-MM-DD
    """
    parametros = {nombre: request.GET.get(nombre) for nombre in ('profesional_id', 'sucursal_id', 'servicio_id', 'dia')}
    if not all(parametros.values()):
        return JsonResponse({'error': 'Se requieren profesional_id, sucursal_id, servicio_id y dia'}, status=400)
    try:
        horas = disponibilidad.horas_disponibles(**parametros)
        dias = disponibilidad.dias_de_atencion(
            profesional_id=parametros['profesional_id'], sucursal_id=parametros['sucursal_id'])
        return JsonResponse({'horas': horas, 'dias_atencion': dias})
    except (ValidationError, ValueError):
        return JsonResponse({'error': 'Parámetros inválidos'}, status=400)
    except ObjectDoesNotExist:
        return JsonResponse({'error': 'No se encontró el profesional, la sucursal o el servicio'}, status=404)
    except Exception:
        return _error_interno(request)
