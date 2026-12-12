"""Intranet médica: agenda del día, atención clínica, buscador e historial de pacientes."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.db import IntegrityError
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from ..decorators import veterinario_required
from ..repositories import citas, mascotas, personas
from ..services import atencion
from ..services.errores import ErrorDeNegocio, mensaje_de_validacion
from ..services.mascotas import registrar_mascota
from ..utils.rut import limpiar_rut


@login_required
@veterinario_required
def dashboard_veterinario(request):
    """Agenda del día del profesional autenticado."""
    profesional = request.user.perfil_profesional
    hoy = timezone.localdate()
    return render(request, 'clinica/dashboard_vet.html', {
        'profesional': profesional, 'citas': citas.citas_del_dia(profesional, hoy), 'hoy': hoy})


@login_required
@veterinario_required
def atender_cita(request, cita_id):
    """Módulo clínico: solo el profesional asignado a la cita puede atenderla."""
    cita = citas.obtener_cita_o_404(cita_id)

    if cita.profesional != request.user.perfil_profesional:
        raise PermissionDenied

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'guardar_atencion':
            try:
                entrada, creada = atencion.guardar_atencion(cita, request.POST.get('descripcion'))
                accion = "guardada" if creada else "actualizada"
                messages.success(request, f"Ficha clínica de {cita.mascota.nombre} {accion}.")
                return redirect('atender_cita', cita_id=cita.id_cita)
            except ErrorDeNegocio as e:
                messages.error(request, str(e))
                return redirect('atender_cita', cita_id=cita_id)
            except IntegrityError:
                messages.error(request, "No se pudo guardar la ficha clínica. Verifica que la descripción esté completa.")

        elif action == 'agregar_enfermedad':
            enfermedad_id = request.POST.get('enfermedad_id')
            if enfermedad_id:
                try:
                    enfermedad = atencion.agregar_diagnostico(cita, enfermedad_id)
                    messages.success(request, f"Diagnóstico registrado: '{enfermedad.descripcion}'.")
                except (ObjectDoesNotExist, ValueError):
                    messages.error(request, "El diagnóstico seleccionado no existe.")
            return redirect('atender_cita', cita_id=cita_id)

        elif action == 'quitar_enfermedad':
            enfermedad_id = request.POST.get('enfermedad_id')
            if enfermedad_id:
                try:
                    enfermedad = atencion.quitar_diagnostico(cita, enfermedad_id)
                    messages.success(request, f"Se retiró el diagnóstico '{enfermedad.descripcion}'.")
                except (ObjectDoesNotExist, ValueError):
                    messages.error(request, "El diagnóstico seleccionado no existe.")
            return redirect('atender_cita', cita_id=cita_id)

    context = {
        'cita': cita,
        'entrada': atencion.obtener_entrada(cita),
        'puede_editar': atencion.puede_editar_atencion(cita),
        'enfermedades_actuales': cita.mascota.enfermedades.all(),
        'enfermedades_disponibles': atencion.enfermedades_disponibles(cita.mascota),
    }
    return render(request, 'clinica/atender.html', context)


@login_required
@veterinario_required
def buscador_pacientes(request):
    """Buscador de pacientes por nombre o RUT del dueño. Responde JSON si la petición es AJAX."""
    query = request.GET.get('q', '').strip()
    resultados = []

    if query:
        resultados = mascotas.buscar_pacientes(query)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        data = [
            {
                'id_mascota': m.id_mascota, 'nombre': m.nombre, 'especie': m.especie,
                'edad': m.edad_calculada, 'dueno_nombre': m.dueno.nombre, 'dueno_rut': m.dueno.rut,
            }
            for m in resultados
        ]
        return JsonResponse({'resultados': data, 'query': query})

    return render(request, 'clinica/buscador.html', {'query': query, 'resultados': resultados})


@login_required
@veterinario_required
def historial_clinico(request, mascota_id):
    """Línea de tiempo clínica de un paciente: atenciones con ficha, de la más reciente a la más antigua."""
    mascota = mascotas.obtener_paciente_o_404(mascota_id)
    historial = citas.historial_clinico_de(mascota)

    return render(request, 'clinica/historial.html', {'mascota': mascota, 'historial': historial})


@login_required
@veterinario_required
def agregar_mascota_veterinario(request):
    """Permite al profesional registrar un paciente nuevo para un dueño ya registrado (por RUT)."""
    if request.method == 'POST':
        rut_limpio = limpiar_rut(request.POST.get('rut_dueno', ''))
        try:
            dueno = personas.obtener_dueno_por_rut(rut_limpio)
        except ObjectDoesNotExist:
            messages.error(request, "El RUT ingresado no corresponde a ningún cliente registrado en el sistema. El dueño debe crear su cuenta primero.")
            return redirect('agregar_mascota_vet')

        nombre = request.POST.get('nombre', '').strip()
        try:
            registrar_mascota(
                dueno=dueno,
                nombre=nombre,
                especie=request.POST.get('especie', '').strip(),
                fec_nac=request.POST.get('fec_nac'),
                n_chip=request.POST.get('n_chip', '').strip() or None,
            )
            messages.success(request, f"Paciente {nombre} agregado con éxito a la cuenta de {dueno.nombre}.")
            return redirect('buscador_pacientes')
        except ErrorDeNegocio as e:
            messages.error(request, str(e))
        except ValidationError as e:
            messages.error(request, mensaje_de_validacion(e))
        except IntegrityError:
            messages.error(request, "No se pudo registrar al paciente. Verifica que el N° de chip no esté repetido.")

    return render(request, 'clinica/agregar_mascota_vet.html')
