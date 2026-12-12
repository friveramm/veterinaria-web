"""Números correlativos (n_cita, n_servicio) sin duplicados bajo concurrencia."""
from django.db import connection, transaction
from django.db.models import Max

# Claves de los bloqueos asesores de PostgreSQL, una por serie de correlativos.
CLAVE_CITAS = 7101
CLAVE_SERVICIOS = 7102


def siguiente_correlativo(modelo, campo, clave_bloqueo, inicio=1):
    """Devuelve el siguiente número de `campo` en `modelo`.

    Debe llamarse dentro de `transaction.atomic()`. En PostgreSQL toma un bloqueo asesor
    de transacción, de modo que dos transacciones no calculan el mismo número; el bloqueo
    se libera al terminar la transacción. La restricción unique del campo es la red de seguridad.
    """
    if not connection.in_atomic_block:
        raise RuntimeError("siguiente_correlativo requiere una transacción activa.")
    if connection.vendor == 'postgresql':
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", [clave_bloqueo])
    maximo = modelo.objects.aggregate(maximo=Max(campo))['maximo']
    return inicio if maximo is None else maximo + 1
