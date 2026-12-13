"""Cancelación de citas por parte del cliente."""
import datetime

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone

from ..models import Cita
from .errores import ErrorDeNegocio


def cancelar_cita(*, dueno, cita_id, ahora=None):
    """Elimina una cita futura y sin atender del dueño, liberando el bloque del profesional.

    Lanza Http404 si la cita no es del dueño y ErrorDeNegocio si ya fue atendida o ya comenzó.
    """
    ahora = ahora or timezone.localtime()
    with transaction.atomic():
        cita = get_object_or_404(Cita.objects.select_related('mascota'), id_cita=cita_id, mascota__dueno=dueno)
        if hasattr(cita, 'entrada'):
            raise ErrorDeNegocio("Esta cita ya fue atendida y no se puede cancelar.")
        inicio = datetime.datetime.combine(cita.dia, cita.hora, tzinfo=ahora.tzinfo)
        if inicio <= ahora:
            raise ErrorDeNegocio("Esta cita ya comenzó o ya pasó, por lo que no se puede cancelar.")
        cita.delete()
    return cita
