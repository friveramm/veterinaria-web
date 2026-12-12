"""Evaluaciones que los clientes dejan sobre una atención."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404

from ..models import Cita, Feedback
from .errores import CitaYaCalificada


def calificar_cita(*, dueno, cita_id, estrellas, comentario):
    """Registra una evaluación única de 1 a 5 estrellas sobre una cita del dueño.

    Lanza CitaYaCalificada si ya existe, ValueError si `estrellas` no es numérico y
    ValidationError si está fuera de rango.
    """
    with transaction.atomic():
        cita = get_object_or_404(Cita, id_cita=cita_id, mascota__dueno=dueno)
        if hasattr(cita, 'feedback'):
            raise CitaYaCalificada(
                "Restricción de seguridad: Esta atención ya fue calificada y las reseñas no pueden ser modificadas.")

        estrellas_int = int(estrellas)
        if estrellas_int < 1 or estrellas_int > 5:
            raise ValidationError("La calificación debe estar entre 1 y 5 estrellas.")

        Feedback.objects.create(cita=cita, n_estrellas=estrellas_int, descripcion=comentario)
    return cita
