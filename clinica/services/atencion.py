"""Atención clínica: fichas de consulta y diagnósticos."""
from django.db import connection, transaction
from django.utils import timezone

from ..models import Diagnostico, Enfermedad, EntradaCita, Mascota
from .errores import ErrorDeNegocio, PatologiaFueraDelCatalogo

CLAVE_CATALOGO_PATOLOGIAS = 7103


def obtener_entrada(cita):
    """Devuelve la entrada clínica de la cita o None si aún no existe."""
    return getattr(cita, 'entrada', None)


def puede_editar_atencion(cita):
    """Las atenciones solo se modifican el mismo día de la cita."""
    return cita.dia == timezone.localdate()


def puede_modificar_diagnosticos(cita):
    return obtener_entrada(cita) is None or puede_editar_atencion(cita)


@transaction.atomic
def guardar_atencion(cita, descripcion):
    """Crea o actualiza la entrada clínica. Devuelve (entrada, creada)."""
    mascota = _bloquear_mascota(cita.mascota_id)
    entrada = EntradaCita.objects.filter(cita=cita).first()
    if entrada and not puede_editar_atencion(cita):
        raise ErrorDeNegocio("Seguridad: El plazo de modificación para esta consulta ha expirado.")
    creada = entrada is None
    entrada = entrada or EntradaCita(cita=cita)
    entrada.descripcion = descripcion
    entrada.save()
    _confirmar_diagnosticos(cita, mascota)
    return entrada, creada


def _bloquear_mascota(mascota_id):
    return Mascota.objects.select_for_update().get(pk=mascota_id)


def _confirmar_diagnosticos(cita, mascota):
    pendientes = Diagnostico.objects.filter(cita_pendiente=cita)
    duplicados = pendientes.filter(enfermedad__in=mascota.enfermedades.all())
    duplicados.delete()
    enfermedad_ids = list(pendientes.values_list('enfermedad_id', flat=True))
    if enfermedad_ids:
        mascota.enfermedades.add(*enfermedad_ids)
        pendientes.update(cita_pendiente=None, registrado_en=timezone.now())


def _validar_cambios_diagnosticos(cita):
    if not puede_editar_atencion(cita) and EntradaCita.objects.filter(cita=cita).exists():
        raise ErrorDeNegocio("El historial de diagnósticos de esta consulta está cerrado.")


def _preparar_diagnostico(cita, enfermedad):
    mascota = _bloquear_mascota(cita.mascota_id)
    _validar_cambios_diagnosticos(cita)
    if not mascota.enfermedades.filter(pk=enfermedad.pk).exists():
        Diagnostico.objects.get_or_create(cita_pendiente=cita, enfermedad=enfermedad, defaults={'mascota': mascota})
    return enfermedad


@transaction.atomic
def agregar_diagnostico(cita, enfermedad_id=None, *, nombre=''):
    if enfermedad_id:
        enfermedad = Enfermedad.objects.get(pk=enfermedad_id)
    else:
        nombre = _validar_nombre_patologia(nombre)
        enfermedad = Enfermedad.objects.filter(descripcion__iexact=nombre).order_by('pk').first()
        if enfermedad is None:
            raise PatologiaFueraDelCatalogo(nombre)
    return _preparar_diagnostico(cita, enfermedad)


def _validar_nombre_patologia(nombre):
    descripcion = ' '.join(nombre.split())
    limite = Enfermedad._meta.get_field('descripcion').max_length
    if not descripcion or len(descripcion) > limite or not descripcion.isprintable():
        raise ErrorDeNegocio(f"Escribe un nombre de patología válido de hasta {limite} caracteres.")
    return descripcion


@transaction.atomic
def crear_diagnostico(cita, nombre):
    """Registra el diagnóstico y reutiliza un nombre equivalente del catálogo."""
    descripcion = _validar_nombre_patologia(nombre)

    # Serializa las altas desde la ficha para reutilizar el mismo nombre ante envíos simultáneos.
    if connection.vendor == 'postgresql':
        with connection.cursor() as cursor:
            cursor.execute('SELECT pg_advisory_xact_lock(%s)', [CLAVE_CATALOGO_PATOLOGIAS])

    enfermedad = Enfermedad.objects.filter(descripcion__iexact=descripcion).order_by('pk').first()
    if enfermedad is None:
        enfermedad = Enfermedad.objects.create(descripcion=descripcion)
    return _preparar_diagnostico(cita, enfermedad)


@transaction.atomic
def quitar_diagnostico(mascota, enfermedad_id, *, cita=None, diagnostico_id=None):
    """Descarta un pendiente propio o conserva el retiro de un diagnóstico confirmado."""
    mascota = _bloquear_mascota(mascota.pk)
    if cita is not None:
        _validar_cambios_diagnosticos(cita)
    enfermedad = Enfermedad.objects.get(pk=enfermedad_id)
    registros = mascota.diagnosticos.filter(enfermedad=enfermedad, retirado_en__isnull=True)
    if diagnostico_id:
        registro = registros.filter(pk=diagnostico_id).first()
        if registro is None:
            raise ErrorDeNegocio("El diagnóstico seleccionado ya no está disponible.")
    else:
        registro = registros.filter(cita_pendiente__isnull=True).first()
        if registro is not None:
            raise ErrorDeNegocio("Actualiza la página y selecciona el diagnóstico que quieres retirar.")

    if registro is not None and registro.cita_pendiente_id is not None:
        if cita is None or registro.cita_pendiente_id != cita.pk:
            raise ErrorDeNegocio("El diagnóstico pendiente pertenece a otra consulta.")
        registro.delete()
        return enfermedad

    if not mascota.enfermedades.filter(pk=enfermedad.pk).exists():
        raise ErrorDeNegocio("El diagnóstico seleccionado ya no está activo.")
    registro = registro or Diagnostico(mascota=mascota, enfermedad=enfermedad)
    registro.retirado_en = timezone.now()
    registro.save()
    mascota.enfermedades.remove(enfermedad)
    return enfermedad


@transaction.atomic
def deshacer_retiro(mascota, diagnostico_id, *, cita=None):
    """Revierte el retiro sobre el mismo registro y recupera la patología activa."""
    mascota = _bloquear_mascota(mascota.pk)
    if cita is not None:
        _validar_cambios_diagnosticos(cita)
    retirado = mascota.diagnosticos.filter(pk=diagnostico_id, retirado_en__isnull=False).first()
    if retirado is None:
        raise ErrorDeNegocio("El retiro seleccionado ya no está disponible.")
    ultimo_retiro = mascota.diagnosticos.filter(enfermedad_id=retirado.enfermedad_id, retirado_en__isnull=False).order_by(
        '-retirado_en', '-pk').first()
    if ultimo_retiro.pk != retirado.pk or mascota.enfermedades.filter(pk=retirado.enfermedad_id).exists():
        raise ErrorDeNegocio("La patología ya está activa o tiene un retiro más reciente.")
    retirado.retirado_en = None
    retirado.save(update_fields=['retirado_en'])
    mascota.enfermedades.add(retirado.enfermedad_id)


def enfermedades_disponibles(cita):
    """Catálogo sin patologías ya registradas o pendientes en esta consulta."""
    return Enfermedad.objects.exclude(
        pk__in=cita.mascota.enfermedades.all()).exclude(
        pk__in=Diagnostico.objects.filter(cita_pendiente=cita).values('enfermedad_id')).order_by('descripcion', 'pk')
