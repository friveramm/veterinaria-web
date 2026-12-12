"""Atención clínica: fichas de consulta y diagnósticos."""
from django.utils import timezone

from ..models import Enfermedad, EntradaCita
from .errores import ErrorDeNegocio


def obtener_entrada(cita):
    """Devuelve la entrada clínica de la cita o None si aún no existe."""
    return getattr(cita, 'entrada', None)


def puede_editar_atencion(cita):
    """Las atenciones solo se modifican el mismo día de la cita."""
    return cita.dia == timezone.localdate()


def guardar_atencion(cita, descripcion):
    """Crea o actualiza la entrada clínica. Devuelve (entrada, creada)."""
    entrada = obtener_entrada(cita)
    if entrada and not puede_editar_atencion(cita):
        raise ErrorDeNegocio("Seguridad: El plazo de modificación para esta consulta ha expirado.")
    if entrada:
        entrada.descripcion = descripcion
        entrada.save()
        return entrada, False
    entrada = EntradaCita(cita=cita, descripcion=descripcion)
    entrada.save()
    return entrada, True


def agregar_diagnostico(cita, enfermedad_id):
    enfermedad = Enfermedad.objects.get(id_enfermedad=enfermedad_id)
    cita.mascota.enfermedades.add(enfermedad)
    return enfermedad


def quitar_diagnostico(cita, enfermedad_id):
    enfermedad = Enfermedad.objects.get(id_enfermedad=enfermedad_id)
    cita.mascota.enfermedades.remove(enfermedad)
    return enfermedad


def enfermedades_disponibles(mascota):
    """Enfermedades del catálogo que la mascota todavía no tiene diagnosticadas."""
    return Enfermedad.objects.exclude(
        id_enfermedad__in=mascota.enfermedades.values_list('id_enfermedad', flat=True))
