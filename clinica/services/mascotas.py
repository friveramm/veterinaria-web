"""Alta de mascotas y asignación de su ficha clínica."""
import datetime

from django.db import connection, transaction
from django.db.models import Max
from django.utils import timezone

from ..models import Ficha, Mascota
from ..repositories.mascotas import existe_mascota_del_dueno
from .entradas import validar_longitudes
from .errores import ErrorDeNegocio


def obtener_siguiente_n_ficha():
    """Devuelve el siguiente número correlativo de ficha.

    En PostgreSQL usa la secuencia nativa (atómica) y salta los números ya ocupados: tras cargar
    fixtures con fichas la secuencia queda atrasada. En otros motores, usados solo en las pruebas,
    calcula el máximo actual más uno.
    """
    if connection.vendor == 'postgresql':
        with connection.cursor() as cursor:
            while True:
                cursor.execute("SELECT nextval('clinica_ficha_n_ficha_seq')")
                numero = cursor.fetchone()[0]
                if not Ficha.objects.filter(n_ficha=numero).exists():
                    return numero
    return (Ficha.objects.aggregate(maximo=Max('n_ficha'))['maximo'] or 0) + 1


def validar_fecha_nacimiento(fec_nac):
    """Devuelve la fecha como `date`. Lanza ErrorDeNegocio si es inválida o posterior a hoy."""
    try:
        fecha = fec_nac if isinstance(fec_nac, datetime.date) else datetime.date.fromisoformat(str(fec_nac))
    except ValueError:
        raise ErrorDeNegocio("La fecha de nacimiento no es válida.")
    if fecha > timezone.localdate():
        raise ErrorDeNegocio("La fecha de nacimiento no puede ser posterior a hoy.")
    return fecha


def registrar_mascota(*, dueno, nombre, especie, fec_nac, n_chip=None):
    """Crea la mascota y su ficha en una transacción. Devuelve (mascota, n_ficha)."""
    if not (nombre and especie and fec_nac):
        raise ErrorDeNegocio("El nombre, la especie y la fecha de nacimiento son obligatorios.")
    validar_longitudes(Mascota, nombre=nombre, especie=especie, n_chip=n_chip)
    fec_nac = validar_fecha_nacimiento(fec_nac)
    if existe_mascota_del_dueno(dueno, nombre, especie, fec_nac):
        raise ErrorDeNegocio(
            f"Ya tienes registrada a {nombre.strip()} ({especie.strip()}) nacida el {fec_nac:%d/%m/%Y}. "
            "Si es otra mascota, revisa su fecha de nacimiento.")
    with transaction.atomic():
        mascota = Mascota.objects.create(
            nombre=nombre, dueno=dueno, especie=especie, fec_nac=fec_nac, n_chip=n_chip)
        n_ficha = obtener_siguiente_n_ficha()
        Ficha.objects.create(n_ficha=n_ficha, mascota=mascota)
    return mascota, n_ficha
