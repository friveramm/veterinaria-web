"""Consultas sobre mascotas y pacientes."""
from django.db.models import Q
from django.shortcuts import get_object_or_404

from ..models import Mascota


def mascotas_de_dueno(dueno):
    return Mascota.objects.filter(dueno=dueno)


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
        Mascota.objects.select_related('dueno').prefetch_related('enfermedades'), id_mascota=mascota_id)
