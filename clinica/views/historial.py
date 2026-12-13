"""Expediente clínico y acciones sobre el historial patológico."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.shortcuts import redirect, render

from ..decorators import veterinario_required
from ..repositories import citas, mascotas
from ..services import atencion
from ..services.errores import ErrorDeNegocio


@login_required
@veterinario_required
def historial_clinico(request, mascota_id):
    """Línea de tiempo clínica de un paciente: atenciones con ficha, de la más reciente a la más antigua."""
    mascota = mascotas.obtener_paciente_o_404(mascota_id)
    historial = citas.historial_clinico_de(mascota)
    puede_deshacer = historial.filter(profesional=request.user.perfil_profesional).exists()

    if request.method == 'POST':
        if request.POST.get('action') != 'deshacer_retiro' or not puede_deshacer:
            raise PermissionDenied
        cambiar_retiro(request, mascota)
        return redirect('historial_clinico', mascota_id=mascota_id)

    return render(request, 'clinica/historial.html', {
        'mascota': mascota, 'historial': historial, 'diagnosticos': mascotas.historial_patologico(mascota),
        'puede_modificar_diagnosticos': puede_deshacer,
    })


def cambiar_retiro(request, mascota, *, cita=None):
    diagnostico_id = request.POST.get('diagnostico_id')
    try:
        if request.POST.get('action') == 'deshacer_retiro':
            atencion.deshacer_retiro(mascota, diagnostico_id, cita=cita)
        else:
            atencion.quitar_diagnostico(mascota, request.POST.get('enfermedad_id', ''),
                                       cita=cita, diagnostico_id=diagnostico_id)
    except ErrorDeNegocio as e:
        messages.error(request, str(e))
    except (ObjectDoesNotExist, ValueError):
        messages.error(request, "El diagnóstico seleccionado no existe.")
