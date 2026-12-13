"""Consultas sobre mascotas y pacientes."""
from django.db.models import Q
from django.shortcuts import get_object_or_404

from ..models import Diagnostico, Mascota


def mascotas_de_dueno(dueno):
    return Mascota.objects.filter(dueno=dueno)


def mascotas_con_ficha_de_dueno(dueno):
    """Mascotas del dueño con su ficha clínica, ordenadas por nombre."""
    return Mascota.objects.filter(dueno=dueno).select_related('ficha').order_by('nombre')


def obtener_mascota_con_ficha_del_dueno_o_404(dueno, mascota_id):
    return get_object_or_404(mascotas_con_ficha_de_dueno(dueno), pk=mascota_id, ficha__isnull=False)


def existe_mascota_del_dueno(dueno, nombre, especie, fec_nac):
    """Indica si el dueño ya tiene una mascota con el mismo nombre, especie y fecha de nacimiento."""
    return Mascota.objects.filter(
        dueno=dueno, nombre__iexact=nombre.strip(), especie__iexact=especie.strip(), fec_nac=fec_nac).exists()


def buscar_pacientes(texto):
    """Mascotas cuyo nombre o RUT de dueño contiene el texto."""
    return Mascota.objects.filter(
        Q(nombre__icontains=texto) | Q(dueno__rut__icontains=texto)).select_related('dueno')


def obtener_paciente_o_404(mascota_id):
    return get_object_or_404(
        Mascota.objects.select_related('dueno'), id_mascota=mascota_id)


def historial_patologico(mascota, *, cita=None):
    """Incluye las patologías previas al registro de fechas y los pendientes de la consulta."""
    registros = mascota.diagnosticos.filter(cita_pendiente__isnull=True)
    activos = {registro.enfermedad_id: registro for registro in registros.filter(
        retirado_en__isnull=True).select_related('enfermedad')}
    vigentes = [activos.get(enfermedad.pk) or Diagnostico(enfermedad=enfermedad)
                for enfermedad in mascota.enfermedades.order_by('descripcion', 'pk')]
    retirados = registros.filter(retirado_en__isnull=False).select_related('enfermedad').order_by('-retirado_en', '-pk')
    enfermedades_vigentes = {registro.enfermedad_id for registro in vigentes}
    episodios_visibles = {(registro.enfermedad_id, registro.registrado_en) for registro in vigentes}
    retiros_visibles = []
    for registro in retirados:
        episodio = (registro.enfermedad_id, registro.registrado_en)
        if episodio in episodios_visibles:
            continue
        episodios_visibles.add(episodio)
        registro.puede_deshacer = registro.enfermedad_id not in enfermedades_vigentes
        enfermedades_vigentes.add(registro.enfermedad_id)
        retiros_visibles.append(registro)
    pendientes = (mascota.diagnosticos.filter(cita_pendiente=cita).select_related('enfermedad').order_by('pk')
                  if cita is not None else ())
    return [*pendientes, *vigentes, *retiros_visibles]
