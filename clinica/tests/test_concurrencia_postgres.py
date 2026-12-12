"""Pruebas de concurrencia que solo tienen sentido en PostgreSQL (bloqueo asesor y secuencias).

Se omiten con SQLite. Para ejecutarlas, apunta `DATABASES` a un PostgreSQL de pruebas que tenga la
secuencia `clinica_ficha_n_ficha_seq` (paso manual del README) en la base plantilla `template1`.
"""
import threading
import time
from unittest import skipUnless

from django.db import IntegrityError, connection, transaction
from django.db.models import Max
from django.test import TransactionTestCase

from clinica.models import Servicio
from clinica.services.correlativos import CLAVE_SERVICIOS, siguiente_correlativo
from clinica.services.mascotas import obtener_siguiente_n_ficha

HILOS = 8


def ejecutar_en_paralelo(tarea, cantidad=HILOS):
    """Ejecuta `tarea(indice)` en hilos simultáneos (una conexión por hilo). Devuelve (resultados, errores)."""
    barrera = threading.Barrier(cantidad)
    resultados, errores = [], []

    def trabajo(indice):
        try:
            barrera.wait()
            resultados.append(tarea(indice))
        except Exception as e:  # se informan al hilo principal
            errores.append(e)
        finally:
            connection.close()

    hilos = [threading.Thread(target=trabajo, args=(i,)) for i in range(cantidad)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join()
    return resultados, errores


@skipUnless(connection.vendor == 'postgresql', 'Requiere PostgreSQL')
class CorrelativosConcurrentesTest(TransactionTestCase):
    def crear_servicio(self, numero, indice):
        Servicio.objects.create(n_servicio=numero, descripcion=f'S{indice}', monto=1)

    def test_con_bloqueo_no_hay_duplicados(self):
        def tarea(indice):
            with transaction.atomic():
                numero = siguiente_correlativo(Servicio, 'n_servicio', CLAVE_SERVICIOS, inicio=100)
                time.sleep(0.2)  # ensancha la ventana de carrera: sin bloqueo, todos leerían el mismo máximo
                self.crear_servicio(numero, indice)
            return numero

        numeros, errores = ejecutar_en_paralelo(tarea)
        self.assertEqual(errores, [])
        self.assertEqual(sorted(numeros), list(range(100, 100 + HILOS)))
        self.assertEqual(Servicio.objects.count(), HILOS)

    def test_control_sin_bloqueo_si_se_duplica(self):
        """Control negativo: calcular máximo + 1 sin bloqueo provoca choques; la prueba anterior sí detecta la carrera."""
        def tarea(indice):
            with transaction.atomic():
                maximo = Servicio.objects.aggregate(m=Max('n_servicio'))['m']
                numero = 100 if maximo is None else maximo + 1
                time.sleep(0.2)
                self.crear_servicio(numero, indice)
            return numero

        numeros, errores = ejecutar_en_paralelo(tarea)
        self.assertTrue(errores, 'Sin bloqueo debía haber al menos un choque de n_servicio')
        self.assertTrue(all(isinstance(e, IntegrityError) for e in errores))


@skipUnless(connection.vendor == 'postgresql', 'Requiere PostgreSQL')
class SecuenciaDeFichasTest(TransactionTestCase):
    def test_la_secuencia_nativa_entrega_numeros_unicos_en_paralelo(self):
        def tarea(indice):
            with transaction.atomic():
                return obtener_siguiente_n_ficha()

        numeros, errores = ejecutar_en_paralelo(tarea)
        self.assertEqual(errores, [])
        self.assertEqual(len(set(numeros)), HILOS)


@skipUnless(connection.vendor == 'postgresql', 'Requiere PostgreSQL')
class SecuenciaAtrasadaTest(TransactionTestCase):
    """Tras cargar fixtures con fichas, la secuencia nativa queda atrasada: no debe repetir números."""

    def test_salta_los_numeros_de_ficha_ya_ocupados(self):
        from clinica.models import Dueno, Ficha, Mascota
        from django.contrib.auth.models import User
        dueno = Dueno.objects.create(user=User.objects.create_user('d'), rut='123456785', nombre='D',
                                     direccion='x', correo='d@t.cl', fono='+56912345678')
        for n in (1, 2, 3):
            Ficha.objects.create(n_ficha=n, mascota=Mascota.objects.create(
                nombre=f'M{n}', dueno=dueno, especie='Canino', fec_nac='2020-01-01'))
        with connection.cursor() as cursor:
            cursor.execute("SELECT setval('clinica_ficha_n_ficha_seq', 1, false)")  # secuencia atrasada
        self.assertEqual(obtener_siguiente_n_ficha(), 4)
