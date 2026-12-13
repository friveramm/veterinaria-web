"""Intranet de jefatura: dashboard de analíticas, catálogos y administración del personal."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import DatabaseError, IntegrityError
from django.db.models import ProtectedError
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import formats, timezone

from ..decorators import jefe_required
from ..repositories import catalogos, personas
from ..services import catalogo, profesionales
from ..services.errores import ErrorDeNegocio, mensaje_de_validacion
from ..services.horarios import MINIMO_MINUTOS_TURNO, version_de_horarios
from ..services.metricas import metricas_dashboard


@login_required
@jefe_required
def dashboard_jefatura(request):
    """Métricas del mes y formularios rápidos para mantener los catálogos de cargos y servicios."""
    hoy = timezone.localdate()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'crear_cargo':
            try:
                descripcion, creado = catalogo.crear_cargo(request.POST.get('descripcion', ''))
            except ErrorDeNegocio as e:
                messages.error(request, str(e))
                return redirect('dashboard_jefatura')
            if creado:
                messages.success(request, f"Nuevo cargo '{descripcion}' creado con éxito.")
            else:
                messages.warning(request, f"El cargo '{descripcion}' ya se encuentra registrado en el catálogo.")
            return redirect('dashboard_jefatura')

        elif action == 'crear_servicio':
            try:
                descripcion, creado = catalogo.crear_servicio(
                    request.POST.get('descripcion', ''), request.POST.get('monto'), request.POST.get('duracion'))
            except ErrorDeNegocio as e:
                messages.error(request, str(e))
                return redirect('dashboard_jefatura')
            except ValidationError as e:
                messages.error(request, mensaje_de_validacion(e))
                return redirect('dashboard_jefatura')
            if creado:
                messages.success(request, f"Servicio '{descripcion}' incorporado al catálogo.")
            else:
                messages.warning(request, f"El servicio '{descripcion}' ya existe.")
            return redirect('dashboard_jefatura')

        elif action == 'eliminar_servicio':
            try:
                nombre = catalogo.eliminar_servicio(request.POST.get('servicio_id'))
                messages.success(request, f"El servicio '{nombre}' fue eliminado del catálogo exitosamente.")
            except ProtectedError:
                messages.error(request, "BLOQUEO DE SEGURIDAD: No puedes eliminar este servicio porque ya existen pacientes agendados o un historial médico asociado. Para dejar de ofrecerlo al público, edita la ficha de tus profesionales y desmarca esta especialidad.")
            except (ObjectDoesNotExist, ValidationError):
                messages.error(request, "El servicio seleccionado no existe.")
            return redirect('dashboard_jefatura')

    context = {
        **metricas_dashboard(hoy),
        'cargos': catalogos.listar_cargos(),
        'servicios': catalogos.listar_servicios_por_monto_descendente(),
        'sucursales': catalogos.listar_sucursales(),
        'mes_nombre': formats.date_format(hoy, 'F Y'),
        'minimo_letras_catalogo': catalogo.MINIMO_LETRAS_NOMBRE,
        'monto_minimo_servicio': catalogo.MONTO_MINIMO_SERVICIO,
        'duracion_minima_servicio': catalogo.DURACION_MINIMA_SERVICIO,
    }
    return render(request, 'clinica/dashboard_jefe.html', context)


@login_required
@jefe_required
def gestion_profesionales(request):
    return redirect(f"{reverse('dashboard_jefatura')}#equipo")


@login_required
@jefe_required
def administrar_profesional(request, profesional_id=None, horario_id=None):
    """Alta y edición de profesionales, sus turnos semanales y su desvinculación."""
    profesional = None
    horarios = []
    total_horas = 0
    horario_edicion = None
    datos_horario = {}
    error_horario = ''

    if profesional_id:
        profesional = personas.obtener_profesional_o_404(profesional_id)
        horarios = personas.horarios_de_profesional(profesional)
        total_horas = profesionales.horas_semanales(turno for turno in horarios if turno.activo)
        if horario_id:
            horario_edicion = personas.obtener_horario_de_profesional_o_404(profesional, horario_id)
            datos_horario = {
                'sucursal_id': str(horario_edicion.sucursal_id),
                'dia_semana': str(horario_edicion.dia_semana),
                'hora_inicio': horario_edicion.hora_inicio.isoformat(),
                'hora_fin': horario_edicion.hora_fin.isoformat(),
            }

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'guardar_profesional':
            post = request.POST
            try:
                guardado, creado = profesionales.guardar_profesional(
                    profesional=profesional,
                    rut=post.get('rut'),
                    primer_nombre=post.get('primer_nombre', ''),
                    segundo_nombre=post.get('segundo_nombre', ''),
                    primer_apellido=post.get('primer_apellido', ''),
                    segundo_apellido=post.get('segundo_apellido', ''),
                    cargo_id=post.get('cargo'),
                    sucursal_id=post.get('sucursal'),
                    servicios_ids=post.getlist('servicios'),
                    username=post.get('username'),
                    password=post.get('password'),
                    email=post.get('email'),
                )
                if creado:
                    messages.success(request, f"Profesional {guardado.nombre} incorporado al staff con éxito.")
                else:
                    messages.success(request, f"Datos de {guardado.nombre} actualizados.")
                return redirect('administrar_profesional', profesional_id=guardado.id_profesional)
            except ErrorDeNegocio as e:
                messages.error(request, str(e))
                if profesional:
                    return redirect('administrar_profesional', profesional_id=profesional.id_profesional)
                return redirect('crear_profesional')
            except ValidationError as e:
                messages.error(request, mensaje_de_validacion(e))
            except IntegrityError:
                messages.error(request, "No se pudo guardar al profesional. Verifica que el usuario y el RUT no estén repetidos y que el cargo y la sucursal existan.")

        elif action in {'agregar_horario', 'editar_horario'} and profesional:
            if (action == 'editar_horario') != (horario_edicion is not None):
                messages.error(request, "Selecciona el turno que quieres editar.")
                return redirect('administrar_profesional', profesional_id=profesional_id)
            datos_horario = {
                'sucursal_id': request.POST.get('sucursal_horario', ''),
                'dia_semana': request.POST.get('dia_semana', ''),
                'hora_inicio': request.POST.get('hora_inicio', ''),
                'hora_fin': request.POST.get('hora_fin', ''),
            }
            try:
                if horario_edicion:
                    profesionales.editar_horario(profesional, horario_id, **datos_horario)
                    messages.success(request, "Turno actualizado.")
                else:
                    profesionales.agregar_horario(profesional, **datos_horario)
                    messages.success(request, "Bloque horario laboral añadido correctamente.")
            except ErrorDeNegocio as e:
                error_horario = str(e)
            except ValidationError as e:
                error_horario = mensaje_de_validacion(e)
            except IntegrityError:
                error_horario = "No se pudo guardar el turno. Comprueba si ya existe otro turno a esa hora."
            else:
                return redirect('administrar_profesional', profesional_id=profesional_id)
            if not horario_edicion:
                messages.error(request, error_horario)
                return redirect('administrar_profesional', profesional_id=profesional_id)

        elif action == 'quitar_horario' and profesional:
            try:
                profesionales.quitar_horario(profesional, request.POST.get('horario_id'))
                messages.success(request, "Turno eliminado de la agenda del profesional.")
            except ErrorDeNegocio as e:
                messages.error(request, str(e))
            return redirect('administrar_profesional', profesional_id=profesional.id_profesional)

        elif action == 'dar_de_baja' and profesional:
            try:
                profesionales.dar_de_baja(profesional)
                messages.success(request, f"El profesional {profesional.nombre} ha sido desvinculado. Su acceso fue revocado y su agenda eliminada, pero su historial médico se mantiene intacto por razones legales.")
                return redirect('dashboard_jefatura')
            except DatabaseError:
                messages.error(request, "No se pudo desvincular al profesional. Intenta nuevamente.")

    context = {
        'profesional': profesional,
        'horarios': horarios,
        'total_horas': total_horas,
        'semana': personas.semana_laboral(horarios),
        'version_horaria': version_de_horarios(horarios),
        'minimo_minutos_turno': MINIMO_MINUTOS_TURNO,
        'horario_edicion': horario_edicion,
        'datos_horario': datos_horario,
        'error_horario': error_horario,
        'cargos': catalogos.listar_cargos(),
        'sucursales': catalogos.listar_sucursales(),
        'servicios': catalogos.listar_servicios(),
        'dias_semana': catalogos.DIAS_SEMANA,
    }
    return render(request, 'clinica/administrar_profesional.html', context)
