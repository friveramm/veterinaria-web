import datetime

from django.urls import reverse
from django.utils import timezone

from clinica.models import Cita
from clinica.services.disponibilidad import dias_de_atencion, horas_disponibles

from .base import BaseTest, proximo_dia_semana


class HorasDisponiblesTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.lunes = proximo_dia_semana(0)
        self.crear_horario(self.prof, dia_semana=0, inicio='09:00', fin='11:00')

    def horas(self, dia=None, **extra):
        return horas_disponibles(
            profesional_id=self.prof.id_profesional, sucursal_id=self.sucursal.id_sucursal,
            servicio_id=self.servicio.id_servicio, dia=dia or self.lunes, **extra)

    def test_ofrece_bloques_cada_15_minutos_dentro_del_horario(self):
        self.assertEqual(self.horas(), ['09:00', '09:15', '09:30', '09:45', '10:00', '10:15', '10:30'])

    def test_excluye_horas_que_chocan_con_una_cita(self):
        self.crear_cita(self.prof, self.crear_mascota(self.crear_dueno()), dia=self.lunes, hora='09:30')
        self.assertEqual(self.horas(), ['09:00', '10:00', '10:15', '10:30'])

    def test_dia_sin_horario_no_ofrece_horas(self):
        self.assertEqual(self.horas(self.lunes + datetime.timedelta(days=1)), [])

    def test_hoy_solo_ofrece_horas_futuras(self):
        hoy = self.lunes
        ahora = timezone.make_aware(datetime.datetime.combine(hoy, datetime.time(10, 0)))
        self.assertEqual(self.horas(ahora=ahora), ['10:15', '10:30'])

    def test_dia_pasado_no_ofrece_horas(self):
        self.assertEqual(self.horas(datetime.date.today() - datetime.timedelta(days=7)), [])

    def test_servicio_que_el_profesional_no_realiza_no_ofrece_horas(self):
        self.prof.servicios.clear()
        self.assertEqual(self.horas(), [])

    def test_dias_de_atencion(self):
        self.crear_horario(self.prof, dia_semana=2)
        self.assertEqual(
            dias_de_atencion(profesional_id=self.prof.id_profesional, sucursal_id=self.sucursal.id_sucursal), [0, 2])

    def test_hora_ofrecida_se_puede_agendar_y_deja_de_ofrecerse(self):
        dueno = self.crear_dueno()
        mascota = self.crear_mascota(dueno)
        self.client.force_login(dueno.user)
        self.client.post(reverse('pagina_agendar'), {
            'mascota': mascota.id_mascota, 'sucursal': self.sucursal.id_sucursal,
            'servicio': self.servicio.id_servicio, 'profesional': self.prof.id_profesional,
            'dia': self.lunes.isoformat(), 'hora': self.horas()[0]})
        self.assertEqual(Cita.objects.count(), 1)
        self.assertEqual(self.horas(), ['09:30', '09:45', '10:00', '10:15', '10:30'])


class ApiHorasDisponiblesTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.lunes = proximo_dia_semana(0)
        self.crear_horario(self.prof, dia_semana=0, inicio='09:00', fin='10:00')
        self.dueno = self.crear_dueno()

    def consultar(self, **cambios):
        parametros = {
            'profesional_id': self.prof.id_profesional, 'sucursal_id': self.sucursal.id_sucursal,
            'servicio_id': self.servicio.id_servicio, 'dia': self.lunes.isoformat()}
        parametros.update(cambios)
        return self.client.get(reverse('api_horas_disponibles'), parametros)

    def test_devuelve_horas_y_dias_de_atencion(self):
        self.client.force_login(self.dueno.user)
        respuesta = self.consultar()
        self.assertEqual(respuesta.json(), {'horas': ['09:00', '09:15', '09:30'], 'dias_atencion': [0]})

    def test_exige_sesion_de_cliente(self):
        self.assertEqual(self.consultar().status_code, 302)
        self.client.force_login(self.prof.user)
        self.assertEqual(self.consultar().status_code, 302)

    def test_parametros_invalidos(self):
        self.client.force_login(self.dueno.user)
        self.assertEqual(self.consultar(dia='no-es-fecha').status_code, 400)
        self.assertEqual(self.consultar(profesional_id='x').status_code, 400)
        self.assertEqual(self.client.get(reverse('api_horas_disponibles')).status_code, 400)

    def test_identificador_inexistente(self):
        self.client.force_login(self.dueno.user)
        self.assertEqual(self.consultar(servicio_id='00000000-0000-0000-0000-000000000000').status_code, 404)
