"""Endpoints JSON usados por el JavaScript de las pantallas (validación y autocompletado)."""
import datetime
import logging
import uuid

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.http import JsonResponse

from ..decorators import dueno_required, jefe_required, limitar_peticiones, veterinario_required
from ..repositories import catalogos, mascotas, personas
from ..repositories.personas import (
    correo_en_uso, profesional_con_rut, rut_dueno_en_uso, username_en_uso,
)
from ..utils.rut import limpiar_rut

logger = logging.getLogger(__name__)


def _error_interno(request):
    """Registra la excepción activa y responde sin exponer detalles internos."""
    logger.exception("Error inesperado en %s", request.path)
    return JsonResponse({'error': 'Error interno del servidor'}, status=500)


def obtener_servicios_por_sucursal(request):
    """Servicios ofrecidos por una sucursal. Uso: /api/servicios/?sucursal_id=UUID"""
    sucursal_id = request.GET.get('sucursal_id')
    if not sucursal_id:
        return JsonResponse({'error': 'Se requiere el parámetro sucursal_id'}, status=400)

    try:
        sucursal = catalogos.obtener_sucursal(sucursal_id)
        data = [
            {'id': s.id_servicio, 'descripcion': s.descripcion, 'monto': s.monto, 'divisa': s.divisa}
            for s in catalogos.servicios_de_sucursal(sucursal)
        ]
        return JsonResponse({'servicios': data}, safe=False, status=200)
    except ValidationError:
        return JsonResponse({'error': 'Identificador de sucursal inválido'}, status=400)
    except ObjectDoesNotExist:
        return JsonResponse({'error': 'La sucursal no existe'}, status=404)
    except Exception:
        return _error_interno(request)


def obtener_profesionales_por_servicio(request):
    """Profesionales activos de una sucursal capacitados para un servicio.

    Uso: /api/profesionales/?servicio_id=UUID&sucursal_id=UUID
    """
    servicio_id = request.GET.get('servicio_id')
    sucursal_id = request.GET.get('sucursal_id')

    if not servicio_id or not sucursal_id:
        return JsonResponse({'error': 'Se requieren servicio_id y sucursal_id'}, status=400)

    try:
        # user__is_active=True excluye a los profesionales desvinculados
        profesionales = personas.profesionales_activos_por_servicio(servicio_id, sucursal_id)
        data = [
            {'id': p.id_profesional, 'nombre': p.nombre, 'cargo': p.cargo.descripcion}
            for p in profesionales
        ]
        return JsonResponse({'profesionales': data}, safe=False, status=200)
    except ValidationError:
        return JsonResponse({'error': 'Identificador inválido'}, status=400)
    except Exception:
        return _error_interno(request)


@login_required
@jefe_required
def api_validar_datos_profesional(request):
    """Indica si el username o el RUT ya existen antes de enviar el formulario de profesional."""
    username = request.GET.get('username', '').strip()
    rut = request.GET.get('rut', '').strip()
    exclude_id = request.GET.get('exclude_id', '').strip()

    if exclude_id:
        try:
            uuid.UUID(exclude_id)
        except ValueError:
            return JsonResponse({'error': 'Identificador inválido'}, status=400)

    data = {'username_usado': False, 'rut_usado': False, 'rut_dueno': ''}

    if username and username_en_uso(username):
        data['username_usado'] = True

    if rut:
        # exclude_id evita que un profesional en edición choque con su propio RUT
        existente = profesional_con_rut(rut, excluir_id=exclude_id)
        if existente:
            data['rut_usado'] = True
            data['rut_dueno'] = existente.nombre

    return JsonResponse(data)


@limitar_peticiones('validar_cliente', maximo=60, ventana=60, json=True)
def api_validar_datos_cliente(request):
    """Indica si el username, el correo o el RUT ya existen en el registro público de clientes."""
    username = request.GET.get('username', '').strip()
    rut = request.GET.get('rut', '').strip()
    email = request.GET.get('email', '').strip()

    return JsonResponse({
        'username_usado': bool(username) and username_en_uso(username),
        'rut_usado': bool(rut) and rut_dueno_en_uso(rut),
        'email_usado': bool(email) and correo_en_uso(email),
    })


@login_required
@veterinario_required
def api_buscar_dueno_por_rut(request):
    """Autocompletado: clientes cuyo RUT contiene lo que el veterinario está tecleando."""
    rut_limpio = limpiar_rut(request.GET.get('rut', ''))

    # Con menos de 6 caracteres no se busca para no saturar la base de datos
    if len(rut_limpio) < 6:
        return JsonResponse({'resultados': []})

    duenos = personas.buscar_duenos_por_rut(rut_limpio)
    return JsonResponse({'resultados': [{'rut_bd': d.rut, 'nombre': d.nombre} for d in duenos]})


@login_required
@dueno_required
@limitar_peticiones('validar_mascota', maximo=60, ventana=60, json=True)
def api_validar_mascota(request):
    """Indica si el cliente ya registró una mascota con el mismo nombre, especie y fecha de nacimiento."""
    nombre = request.GET.get('nombre', '').strip()
    especie = request.GET.get('especie', '').strip()
    try:
        fec_nac = datetime.date.fromisoformat(request.GET.get('fec_nac', ''))
    except ValueError:
        return JsonResponse({'repetida': False})
    repetida = bool(nombre and especie) and mascotas.existe_mascota_del_dueno(
        request.user.perfil_dueno, nombre, especie, fec_nac)
    return JsonResponse({'repetida': repetida})
