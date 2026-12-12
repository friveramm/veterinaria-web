import datetime

from django.contrib.auth.models import User
from django.urls import reverse

from clinica.models import Cargo, HorarioLaboral, Profesional, Servicio

from .base import BaseTest, RUT_INVALIDO, RUT_VALIDO_1


class DashboardJefaturaTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.crear_jefe())
        self.url = reverse('dashboard_jefatura')

    def test_metricas_de_recaudacion_y_rankings(self):
        prof = self.crear_profesional()
        mascota = self.crear_mascota(self.crear_dueno())
        hoy = datetime.date.today()
        self.crear_cita(prof, mascota, dia=hoy, n_cita=1, con_entrada=True)
        self.crear_cita(prof, mascota, dia=hoy, hora='11:00', n_cita=2)
        respuesta = self.client.get(self.url)
        self.assertEqual(respuesta.context['recaudacion_mes'], 20000)
        self.assertEqual(respuesta.context['metricas_sucursales'][0].num_citas, 2)
        self.assertEqual(respuesta.context['ranking_profesionales'][0].num_citas, 2)

    def test_crear_cargo_sin_duplicar(self):
        self.client.post(self.url, {'action': 'crear_cargo', 'descripcion': ' Auxiliar '})
        self.assertTrue(Cargo.objects.filter(descripcion='Auxiliar').exists())
        respuesta = self.client.post(self.url, {'action': 'crear_cargo', 'descripcion': 'auxiliar'})
        self.assertEqual(Cargo.objects.filter(descripcion__iexact='auxiliar').count(), 1)
        self.assertTrue(any('ya se encuentra registrado' in m for m in self.mensajes(respuesta)))

    def test_crear_servicio_asigna_correlativo(self):
        self.client.post(self.url, {'action': 'crear_servicio', 'descripcion': 'Cirugía',
                                    'monto': '50000', 'duracion': '60'})
        servicio = Servicio.objects.get(descripcion='Cirugía')
        self.assertEqual((servicio.n_servicio, servicio.monto, servicio.duracion_minutos), (101, 50000, 60))
        self.client.post(self.url, {'action': 'crear_servicio', 'descripcion': 'cirugía',
                                    'monto': '1', 'duracion': '1'})
        self.assertEqual(Servicio.objects.filter(descripcion__iexact='cirugía').count(), 1)

    def test_eliminar_servicio_libre_y_protegido(self):
        libre = Servicio.objects.create(n_servicio=200, descripcion='Libre', monto=1)
        self.client.post(self.url, {'action': 'eliminar_servicio', 'servicio_id': str(libre.id_servicio)})
        self.assertFalse(Servicio.objects.filter(pk=libre.pk).exists())
        prof = self.crear_profesional()
        self.crear_cita(prof, self.crear_mascota(self.crear_dueno()), n_cita=1)
        respuesta = self.client.post(self.url, {'action': 'eliminar_servicio',
                                                'servicio_id': str(self.servicio.id_servicio)})
        self.assertTrue(Servicio.objects.filter(pk=self.servicio.pk).exists())
        self.assertTrue(any('BLOQUEO DE SEGURIDAD' in m for m in self.mensajes(respuesta)))


class AdministrarProfesionalTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.crear_jefe())

    def datos(self, **cambios):
        datos = {
            'action': 'guardar_profesional', 'rut': RUT_VALIDO_1, 'username': 'nuevovet',
            'password': 'Clave-123', 'email': 'nv@test.cl',
            'primer_nombre': 'Luis', 'segundo_nombre': '', 'primer_apellido': 'Rojas',
            'segundo_apellido': 'Mena', 'cargo': self.cargo.pk,
            'sucursal': str(self.sucursal.id_sucursal), 'servicios': [str(self.servicio.id_servicio)],
        }
        datos.update(cambios)
        return datos

    def test_crea_profesional_con_usuario_y_servicios(self):
        respuesta = self.client.post(reverse('crear_profesional'), self.datos())
        prof = Profesional.objects.get()
        self.assertRedirects(respuesta, reverse('administrar_profesional', args=[prof.id_profesional]),
                             fetch_redirect_response=False)
        self.assertEqual((prof.rut, prof.nombre), ('111111111', 'Luis Rojas Mena'))
        self.assertEqual(prof.user.username, 'nuevovet')
        self.assertEqual(list(prof.servicios.all()), [self.servicio])

    def test_rut_invalido_no_crea_nada(self):
        respuesta = self.client.post(reverse('crear_profesional'), self.datos(rut=RUT_INVALIDO))
        self.assertRedirects(respuesta, reverse('crear_profesional'), fetch_redirect_response=False)
        self.assertEqual(Profesional.objects.count(), 0)
        self.assertFalse(User.objects.filter(username='nuevovet').exists())

    def test_username_duplicado_revierte_la_transaccion(self):
        self.crear_profesional(username='nuevovet', rut='222222222')
        self.client.post(reverse('crear_profesional'), self.datos())
        self.assertEqual(Profesional.objects.count(), 1)

    def test_actualiza_profesional_existente(self):
        prof = self.crear_profesional()
        url = reverse('administrar_profesional', args=[prof.id_profesional])
        self.client.post(url, self.datos(rut='22.222.222-2', primer_nombre='Nuevo', servicios=[]))
        prof.refresh_from_db()
        self.assertEqual((prof.rut, prof.nombre), ('222222222', 'Nuevo Rojas Mena'))
        self.assertEqual(prof.user.first_name, 'Nuevo')
        self.assertEqual(prof.servicios.count(), 0)

    def test_horarios_choque_y_horas_semanales(self):
        prof = self.crear_profesional()
        url = reverse('administrar_profesional', args=[prof.id_profesional])
        bloque = {'action': 'agregar_horario', 'sucursal_horario': str(self.sucursal.id_sucursal),
                  'dia_semana': '0', 'hora_inicio': '09:00', 'hora_fin': '13:00'}
        self.client.post(url, bloque)
        respuesta = self.client.post(url, {**bloque, 'hora_inicio': '12:00', 'hora_fin': '14:00'})
        self.assertTrue(any('Conflictos de agenda' in m for m in self.mensajes(respuesta)))
        self.client.post(url, {**bloque, 'dia_semana': '1', 'hora_inicio': '10:00', 'hora_fin': '12:30'})
        self.assertEqual(HorarioLaboral.objects.filter(profesional=prof).count(), 2)
        self.assertEqual(self.client.get(url).context['total_horas'], 6.5)

    def test_quitar_horario(self):
        prof = self.crear_profesional()
        horario = self.crear_horario(prof)
        url = reverse('administrar_profesional', args=[prof.id_profesional])
        self.client.post(url, {'action': 'quitar_horario', 'horario_id': str(horario.id_horario)})
        self.assertEqual(HorarioLaboral.objects.count(), 0)

    def test_dar_de_baja_revoca_acceso_y_borra_agenda_pero_conserva_citas(self):
        prof = self.crear_profesional()
        cita = self.crear_cita(prof, self.crear_mascota(self.crear_dueno()), n_cita=1)
        url = reverse('administrar_profesional', args=[prof.id_profesional])
        respuesta = self.client.post(url, {'action': 'dar_de_baja'})
        self.assertRedirects(respuesta, reverse('dashboard_jefatura'), fetch_redirect_response=False)
        prof.user.refresh_from_db()
        self.assertFalse(prof.user.is_active)
        self.assertEqual(HorarioLaboral.objects.count(), 0)
        self.assertEqual(prof.citas.get().pk, cita.pk)
