from django.urls import reverse

from clinica.models import Cita, DetalleCita

from .base import BaseTest, proximo_dia_semana


class AgendamientoTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.mascota = self.crear_mascota(self.dueno)
        self.crear_horario(self.prof, dia_semana=0, inicio='09:00', fin='12:00')
        self.client.force_login(self.dueno.user)
        self.url = reverse('pagina_agendar')

    def datos(self, **cambios):
        datos = {
            'mascota': str(self.mascota.id_mascota),
            'sucursal': str(self.sucursal.id_sucursal),
            'servicio': str(self.servicio.id_servicio),
            'profesional': str(self.prof.id_profesional),
            'dia': proximo_dia_semana(0).isoformat(), 'hora': '10:00',
        }
        datos.update(cambios)
        return datos

    def test_agenda_cita_con_detalle_y_monto_del_servicio(self):
        respuesta = self.client.post(self.url, self.datos())
        self.assertRedirects(respuesta, self.url, fetch_redirect_response=False)
        cita = Cita.objects.get()
        self.assertEqual(cita.n_cita, 1)
        self.assertEqual((cita.monto_total, cita.divisa, cita.duracion_minutos), (20000, 'CLP', 30))
        self.assertEqual(str(cita.hora_fin), '10:30:00')
        self.assertEqual(DetalleCita.objects.filter(cita=cita, servicio=self.servicio).count(), 1)

    def test_n_cita_es_correlativo(self):
        self.client.post(self.url, self.datos(hora='09:00'))
        self.client.post(self.url, self.datos(hora='10:00'))
        self.assertEqual(list(Cita.objects.order_by('n_cita').values_list('n_cita', flat=True)), [1, 2])

    def test_rechaza_cita_fuera_del_horario_laboral(self):
        respuesta = self.client.post(self.url, self.datos(hora='13:00'))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Cita.objects.count(), 0)
        self.assertTrue(any('Restricción de negocio' in m for m in self.mensajes(respuesta)))

    def test_rechaza_cita_en_dia_sin_turno(self):
        self.client.post(self.url, self.datos(dia=proximo_dia_semana(1).isoformat()))
        self.assertEqual(Cita.objects.count(), 0)

    def test_rechaza_choque_de_agenda(self):
        self.client.post(self.url, self.datos(hora='10:00'))
        respuesta = self.client.post(self.url, self.datos(hora='10:15'))
        self.assertEqual(Cita.objects.count(), 1)
        self.assertTrue(any('Agenda ocupada' in m for m in self.mensajes(respuesta)))

    def test_permite_citas_contiguas(self):
        self.client.post(self.url, self.datos(hora='10:00'))
        self.client.post(self.url, self.datos(hora='10:30'))
        self.assertEqual(Cita.objects.count(), 2)

    def test_rechaza_mascota_de_otro_dueno(self):
        ajena = self.crear_mascota(self.crear_dueno(username='otro', rut='111111111'), 'Ajena')
        respuesta = self.client.post(self.url, self.datos(mascota=str(ajena.id_mascota)))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(Cita.objects.count(), 0)
        self.assertTrue(any('no existe' in m for m in self.mensajes(respuesta)))

    def test_rechaza_servicio_que_el_profesional_no_realiza(self):
        self.prof.servicios.clear()
        respuesta = self.client.post(self.url, self.datos())
        self.assertEqual(Cita.objects.count(), 0)
        self.assertTrue(any('no cuenta con la especialización' in m for m in self.mensajes(respuesta)))

    def test_get_solo_lista_mascotas_propias(self):
        self.crear_mascota(self.crear_dueno(username='otro', rut='111111111'), 'Ajena')
        respuesta = self.client.get(self.url)
        self.assertEqual([m.nombre for m in respuesta.context['mascotas']], ['Firulais'])

    def test_proximas_citas_solo_futuras_y_propias(self):
        import datetime
        self.crear_cita(self.prof, self.mascota, dia=proximo_dia_semana(0), n_cita=1)
        ayer = datetime.date.today() - datetime.timedelta(days=1)
        self.crear_cita(self.prof, self.mascota, dia=ayer, n_cita=2)
        otra = self.crear_mascota(self.crear_dueno(username='otro', rut='111111111'), 'Ajena')
        self.crear_cita(self.prof, otra, dia=proximo_dia_semana(0), hora='11:00', n_cita=3)
        respuesta = self.client.get(reverse('proximas_citas'))
        self.assertEqual([c.n_cita for c in respuesta.context['citas']], [1])


class ReservasEnElPasadoTest(BaseTest):
    """No se puede agendar en una fecha u hora que ya pasó (la hora local la fija `ahora`)."""

    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.mascota = self.crear_mascota(self.dueno)
        for dia in range(7):
            self.crear_horario(self.prof, dia_semana=dia, inicio='00:00', fin='23:59')

    def agendar(self, dia, hora, ahora):
        from clinica.services.agendamiento import agendar_cita
        return agendar_cita(dueno=self.dueno, mascota_id=self.mascota.id_mascota, sucursal_id=self.sucursal.id_sucursal,
                            servicio_id=self.servicio.id_servicio, profesional_id=self.prof.id_profesional,
                            dia=dia, hora=hora, ahora=ahora)

    def ahora(self, texto='2030-06-10T12:00'):
        import datetime
        from django.utils import timezone
        return datetime.datetime.fromisoformat(texto).replace(tzinfo=timezone.get_current_timezone())

    def test_rechaza_dias_pasados_y_horas_pasadas_de_hoy(self):
        from clinica.services.errores import ErrorDeNegocio
        for dia, hora in (('2030-06-09', '15:00'), ('2030-06-10', '11:59'), ('2030-06-10', '12:00')):
            with self.subTest(dia=dia, hora=hora), self.assertRaises(ErrorDeNegocio):
                self.agendar(dia, hora, self.ahora())
        self.assertEqual(Cita.objects.count(), 0)

    def test_acepta_hoy_mas_tarde_y_dias_futuros(self):
        self.agendar('2030-06-10', '12:01', self.ahora())
        self.agendar('2030-06-11', '08:00', self.ahora())
        self.assertEqual(Cita.objects.count(), 2)

    def test_rechaza_formatos_invalidos(self):
        from clinica.services.errores import ErrorDeNegocio
        for dia, hora in (('31-02-2030', '10:00'), ('2030-06-11', 'tarde'), ('', '')):
            with self.subTest(dia=dia, hora=hora), self.assertRaises(ErrorDeNegocio):
                self.agendar(dia, hora, self.ahora())

    def test_la_vista_muestra_el_mensaje_y_no_crea_la_cita(self):
        import datetime
        self.client.force_login(self.dueno.user)
        ayer = datetime.date.today() - datetime.timedelta(days=1)
        respuesta = self.client.post(reverse('pagina_agendar'), {
            'mascota': str(self.mascota.id_mascota), 'sucursal': str(self.sucursal.id_sucursal),
            'servicio': str(self.servicio.id_servicio), 'profesional': str(self.prof.id_profesional),
            'dia': ayer.isoformat(), 'hora': '10:00'})
        self.assertTrue(any('ya pasó' in m for m in self.mensajes(respuesta)))
        self.assertEqual(Cita.objects.count(), 0)

    def test_el_formulario_limita_la_fecha_y_avisa_en_tiempo_real(self):
        import datetime
        self.client.force_login(self.dueno.user)
        pagina = self.client.get(reverse('pagina_agendar'))
        self.assertContains(pagina, f'min="{datetime.date.today().isoformat()}"')
        self.assertContains(pagina, 'id="momento-feedback"')
        self.assertContains(pagina, 'js/formulario.js')
