"""Guardado conjunto de turnos desde la ficha del profesional."""
import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from ..decorators import jefe_required
from ..repositories import personas
from ..services.errores import ErrorDeNegocio, mensaje_de_validacion
from ..services.horarios import guardar_cambios_horarios
from ..services.semana_laboral import guardar_semana_laboral


@login_required
@jefe_required
@require_POST
def guardar_turnos_profesional(request, profesional_id):
    profesional = personas.obtener_profesional_o_404(profesional_id)
    try:
        if 'semana_horaria' in request.POST:
            dias = json.loads(request.POST['semana_horaria'])
            guardar_semana_laboral(profesional, dias, request.POST.get('version_horaria', ''))
        else:
            cambios = json.loads(request.POST.get('cambios_horario', ''))
            guardar_cambios_horarios(profesional, cambios)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'No se pudieron leer los cambios del cronograma.'}, status=400)
    except ErrorDeNegocio as error:
        return JsonResponse({'error': str(error)}, status=400)
    except ValidationError as error:
        return JsonResponse({'error': mensaje_de_validacion(error)}, status=400)
    except IntegrityError:
        return JsonResponse({'error': 'No se pudieron guardar los cambios. Revisa los turnos y vuelve a intentarlo.'}, status=409)

    messages.success(request, 'Cambios de los turnos guardados.')
    return JsonResponse({'guardado': True})
