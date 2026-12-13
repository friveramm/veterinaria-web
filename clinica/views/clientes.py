"""Portal del cliente (dueño de mascotas): agendar, historial, próximas citas y mascotas."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import IntegrityError
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST, require_safe

from ..decorators import dueno_required
from ..repositories import catalogos, citas, mascotas
from ..services.agendamiento import agendar_cita
from ..services.calificaciones import calificar_cita
from ..services.cancelacion import cancelar_cita
from ..services.errores import CitaYaCalificada, ErrorDeNegocio, mensaje_de_validacion
from ..services.mascotas import registrar_mascota


@login_required
@dueno_required
def pagina_agendar(request):
    """Formulario de agendamiento. El cliente solo puede elegir sus propias mascotas."""
    dueno = request.user.perfil_dueno

    if request.method == 'POST':
        try:
            cita = agendar_cita(
                dueno=dueno,
                mascota_id=request.POST.get('mascota'),
                sucursal_id=request.POST.get('sucursal'),
                servicio_id=request.POST.get('servicio'),
                profesional_id=request.POST.get('profesional'),
                dia=request.POST.get('dia'),
                hora=request.POST.get('hora'),
            )
            messages.success(request, f"¡Cita N° {cita.n_cita} agendada con éxito para {cita.mascota.nombre}!")
            return redirect('pagina_agendar')
        except ErrorDeNegocio as e:
            messages.error(request, str(e))
        except ValidationError as e:
            messages.error(request, f"Restricción de negocio: {mensaje_de_validacion(e)}")
        except (Http404, ObjectDoesNotExist):
            messages.error(request, "La mascota, sucursal, servicio o profesional seleccionado no existe.")
        except IntegrityError:
            messages.error(request, "No se pudo reservar la cita porque otra reserva se registró al mismo tiempo. Intenta nuevamente.")

    mascotas_dueno = mascotas.mascotas_de_dueno(dueno)
    # Solo se fija la mascota si pertenece al cliente (llega desde "Mis Mascotas")
    elegida = str(request.GET.get('mascota', ''))
    mascota_fija = next((m for m in mascotas_dueno if str(m.id_mascota) == elegida), None)
    context = {
        'sucursales': catalogos.listar_sucursales(),
        'mascotas': mascotas_dueno,
        'mascota_fija': mascota_fija,
    }
    return render(request, 'clinica/agendar.html', context)


@login_required
@dueno_required
def historial_cliente(request):
    """Historial de atenciones de las mascotas del cliente. Permite una única calificación por atención."""
    dueno = request.user.perfil_dueno

    if request.method == 'POST':
        try:
            cita = calificar_cita(
                dueno=dueno,
                cita_id=request.POST.get('cita_id'),
                estrellas=request.POST.get('estrellas'),
                comentario=request.POST.get('comentario', '').strip(),
            )
            messages.success(
                request, f"¡Muchas gracias! Tu evaluación sobre la atención de {cita.mascota.nombre} ha sido registrada.")
            return redirect('historial_cliente')
        except CitaYaCalificada as e:
            messages.warning(request, str(e))
            return redirect('historial_cliente')
        except ValueError:
            messages.error(request, "Error de formato en la calificación.")
        except ValidationError as e:
            messages.error(request, mensaje_de_validacion(e))
        except Http404:
            messages.error(request, "La atención seleccionada no existe.")
        except IntegrityError:
            messages.warning(request, "Esta atención ya fue calificada.")

    return render(request, 'clinica/historial_cliente.html',
                  {'citas': citas.citas_atendidas_de_dueno(dueno)})


@login_required
@dueno_required
def proximas_citas(request):
    """Citas agendadas del cliente desde hoy en adelante."""
    hoy = timezone.localdate()
    citas_futuras = citas.proximas_citas_de_dueno(request.user.perfil_dueno, hoy)

    return render(request, 'clinica/proximas_citas.html', {'citas': citas_futuras, 'hoy': hoy})


@login_required
@dueno_required
@require_POST
def cancelar_cita_cliente(request):
    """Cancela una próxima cita del cliente (solo las suyas, futuras y sin atender)."""
    try:
        cita = cancelar_cita(dueno=request.user.perfil_dueno, cita_id=request.POST.get('cita_id'))
        messages.success(request, f"La cita de {cita.mascota.nombre} del {cita.dia:%d/%m/%Y} fue cancelada.")
    except ErrorDeNegocio as e:
        messages.error(request, str(e))
    except (Http404, ValidationError):
        messages.error(request, "La cita seleccionada no existe.")
    return redirect('proximas_citas')


@login_required
@dueno_required
def mis_mascotas(request):
    """Mascotas registradas del cliente con los datos de su ficha."""
    return render(request, 'clinica/mis_mascotas.html',
                  {'mascotas': mascotas.mascotas_con_ficha_de_dueno(request.user.perfil_dueno)})


@login_required
@dueno_required
@require_safe
def ficha_mascota_cliente(request, mascota_id):
    """Ficha clínica de una mascota del cliente, con diagnósticos y atenciones guardados."""
    mascota = mascotas.obtener_mascota_con_ficha_del_dueno_o_404(request.user.perfil_dueno, mascota_id)
    return render(request, 'clinica/ficha_mascota_cliente.html', {
        'mascota': mascota, 'diagnosticos': mascotas.historial_patologico(mascota),
        'historial': citas.historial_clinico_de(mascota),
    })


@login_required
@dueno_required
def agregar_mascota_cliente(request):
    """Permite al dueño registrar una nueva mascota (se le asigna su ficha clínica)."""
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        try:
            _, n_ficha = registrar_mascota(
                dueno=request.user.perfil_dueno,
                nombre=nombre,
                especie=request.POST.get('especie', '').strip(),
                fec_nac=request.POST.get('fec_nac'),
                n_chip=request.POST.get('n_chip', '').strip() or None,
            )
            messages.success(request, f"¡{nombre} ha sido registrado/a con éxito! Su Ficha Clínica es la N° {n_ficha}.")
            return redirect('historial_cliente')
        except ErrorDeNegocio as e:
            messages.error(request, str(e))
        except ValidationError as e:
            messages.error(request, mensaje_de_validacion(e))
        except IntegrityError:
            messages.error(request, "No se pudo registrar la mascota. Verifica que el N° de chip no esté repetido.")

    return render(request, 'clinica/agregar_mascota_cliente.html')
