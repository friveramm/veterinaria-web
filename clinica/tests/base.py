"""Fábricas y utilidades compartidas por las pruebas de la app."""
import datetime

from django.contrib.auth.models import User
from django.contrib.messages import get_messages
from django.core.cache import cache
from django.test import TestCase

from clinica.models import (
    Cargo, Cita, DetalleCita, Dueno, EntradaCita, HorarioLaboral, Mascota,
    Profesional, Servicio, Sucursal,
)

RUT_VALIDO_1 = '11.111.111-1'
RUT_VALIDO_2 = '12.345.678-5'
RUT_VALIDO_3 = '7.654.321-6'
RUT_INVALIDO = '11.111.111-2'

def proximo_dia_semana(dia_semana):
    """Devuelve la próxima fecha futura (al menos 7 días) con el día de semana indicado."""
    fecha = datetime.date.today() + datetime.timedelta(days=7)
    while fecha.weekday() != dia_semana:
        fecha += datetime.timedelta(days=1)
    return fecha

class BaseTest(TestCase):
    """Crea un catálogo mínimo y ofrece ayudantes para autenticar y leer mensajes."""

    @classmethod
    def setUpTestData(cls):
        cls.cargo = Cargo.objects.create(descripcion='Veterinario')
        cls.servicio = Servicio.objects.create(
            n_servicio=100, descripcion='Consulta', monto=20000, duracion_minutos=30)
        cls.sucursal = Sucursal.objects.create(n_sucursal=1, descripcion='Centro')
        cls.sucursal.servicios.add(cls.servicio)

    def setUp(self):
        cache.clear()  # los contadores del límite de peticiones no deben filtrarse entre pruebas

    # Fábricas
    def crear_profesional(self, username='vet1', rut='111111111', con_servicio=True):
        user = User.objects.create_user(username=username, password='x', email=f'{username}@test.cl')
        prof = Profesional.objects.create(
            user=user, rut=rut, nombre=f'Vet {username}', cargo=self.cargo, sucursal=self.sucursal)
        if con_servicio:
            prof.servicios.add(self.servicio)
        return prof

    def crear_dueno(self, username='cli1', rut='123456785'):
        user = User.objects.create_user(username=username, password='x', email=f'{username}@test.cl')
        return Dueno.objects.create(
            user=user, rut=rut, nombre=f'Cliente {username}', direccion='Calle 1',
            correo=f'{username}@test.cl', fono='+56912345678')

    def crear_mascota(self, dueno, nombre='Firulais', n_chip=None):
        return Mascota.objects.create(
            nombre=nombre, dueno=dueno, especie='Perro',
            fec_nac=datetime.date(2020, 1, 1), n_chip=n_chip)

    def crear_horario(self, prof, dia_semana=0, inicio='09:00', fin='18:00'):
        return HorarioLaboral.objects.create(
            profesional=prof, sucursal=self.sucursal, dia_semana=dia_semana,
            hora_inicio=inicio, hora_fin=fin)

    def crear_cita(self, prof, mascota, dia=None, hora='10:00', n_cita=1, con_entrada=False):
        dia = dia or proximo_dia_semana(0)
        if not HorarioLaboral.objects.filter(profesional=prof, dia_semana=dia.weekday()).exists():
            self.crear_horario(prof, dia_semana=dia.weekday())
        cita = Cita(n_cita=n_cita, mascota=mascota, profesional=prof, sucursal=self.sucursal,
                    dia=dia, hora=hora, duracion_minutos=30, monto_total=20000)
        cita.save()
        DetalleCita.objects.create(cita=cita, servicio=self.servicio, monto_total=20000)
        if con_entrada:
            EntradaCita.objects.create(cita=cita, descripcion='Control')
        return cita

    def crear_jefe(self, username='jefe'):
        return User.objects.create_superuser(username=username, password='x', email='j@test.cl')

    # Utilidades
    def mensajes(self, response):
        return [str(m) for m in get_messages(response.wsgi_request)]
