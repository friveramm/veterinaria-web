import datetime
import json

from django.contrib.auth.models import User
from django.urls import reverse

from clinica.models import Cargo, HorarioLaboral, Profesional, Servicio
from clinica.services.horarios import version_de_horarios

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

    def test_servicios_registrados_ordenados_por_monto_descendente(self):
        Servicio.objects.create(n_servicio=101, descripcion='Vacuna', monto=8000)
        Servicio.objects.create(n_servicio=102, descripcion='Cirugía', monto=50000)
        Servicio.objects.create(n_servicio=103, descripcion='Análisis', monto=20000)

        respuesta = self.client.get(self.url)
        self.assertEqual([servicio.descripcion for servicio in respuesta.context['servicios']],
                         ['Cirugía', 'Análisis', 'Consulta', 'Vacuna'])

    def test_crear_servicio_asigna_correlativo(self):
        self.client.post(self.url, {'action': 'crear_servicio', 'descripcion': 'Cirugía',
                                    'monto': '50000', 'duracion': '60'})
        servicio = Servicio.objects.get(descripcion='Cirugía')
        self.assertEqual((servicio.n_servicio, servicio.monto, servicio.duracion_minutos), (101, 50000, 60))
        self.client.post(self.url, {'action': 'crear_servicio', 'descripcion': 'cirugía',
                                    'monto': '1', 'duracion': '1'})
        self.assertEqual(Servicio.objects.filter(descripcion__iexact='cirugía').count(), 1)

    def test_catalogo_valida_nombres_monto_y_duracion_en_el_servidor(self):
        datos = {'action': 'crear_servicio', 'descripcion': 'Élite', 'monto': '4990', 'duracion': '10'}
        for cambios, mensaje in [
            ({'descripcion': 'Ab 123'}, 'al menos 5 letras'),
            ({'descripcion': '   '}, 'al menos 5 letras'),
            ({'monto': '4989'}, '$4.990 CLP'),
            ({'duracion': '9'}, 'al menos 10 minutos'),
        ]:
            with self.subTest(cambios=cambios):
                respuesta = self.client.post(self.url, {**datos, **cambios}, follow=True)
                self.assertContains(respuesta, mensaje)
        self.assertEqual(Servicio.objects.count(), 1)
        respuesta = self.client.post(self.url, {'action': 'crear_cargo', 'descripcion': 'Ab 123'}, follow=True)
        self.assertContains(respuesta, 'al menos 5 letras')
        self.assertFalse(Cargo.objects.filter(descripcion='Ab 123').exists())
        self.client.post(self.url, datos)
        servicio = Servicio.objects.get(descripcion='Élite')
        self.assertEqual((servicio.monto, servicio.duracion_minutos), (4990, 10))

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

    def test_alta_profesional_rechaza_correo_invalido(self):
        respuesta = self.client.post(reverse('crear_profesional'), self.datos(email='ana..perez@clinica.cl'))
        self.assertTrue(any('correo electrónico válido' in mensaje for mensaje in self.mensajes(respuesta)))
        self.assertFalse(User.objects.filter(username='nuevovet').exists())

    def test_rut_invalido_no_crea_nada(self):
        respuesta = self.client.post(reverse('crear_profesional'), self.datos(rut=RUT_INVALIDO))
        self.assertRedirects(respuesta, reverse('crear_profesional'), fetch_redirect_response=False)
        self.assertEqual(Profesional.objects.count(), 0)
        self.assertFalse(User.objects.filter(username='nuevovet').exists())

    def test_username_duplicado_revierte_la_transaccion(self):
        self.crear_profesional(username='nuevovet', rut='222222222')
        self.client.post(reverse('crear_profesional'), self.datos())
        self.assertEqual(Profesional.objects.count(), 1)

    def test_actualiza_profesional_sin_cambiar_su_rut(self):
        prof = self.crear_profesional()
        url = reverse('administrar_profesional', args=[prof.id_profesional])
        self.assertContains(self.client.get(url), 'readonly aria-describedby="rut-profesional-ayuda"')
        self.client.post(url, self.datos(rut='22.222.222-2', primer_nombre='Nuevo', servicios=[]))
        prof.refresh_from_db()
        self.assertEqual((prof.rut, prof.nombre), ('111111111', 'Nuevo Rojas Mena'))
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

    def test_edita_un_turno_existente_desde_el_cronograma(self):
        prof = self.crear_profesional()
        turno = self.crear_horario(prof)
        ficha = reverse('administrar_profesional', args=[prof.pk])
        url = reverse('editar_horario_profesional', args=[prof.pk, turno.pk])
        pagina = self.client.get(ficha)
        self.assertContains(pagina, f'data-turno-id="{turno.pk}"')
        self.assertContains(pagina, 'value="09:00:00"')
        self.assertNotContains(pagina, 'Agregar turno')
        respuesta = self.client.post(url, {
            'action': 'editar_horario', 'sucursal_horario': self.sucursal.pk,
            'dia_semana': '1', 'hora_inicio': '09:30', 'hora_fin': '16:00',
        })
        self.assertRedirects(respuesta, ficha)
        turno.refresh_from_db()
        self.assertEqual((turno.dia_semana, turno.hora_inicio, turno.hora_fin),
                         (1, datetime.time(9, 30), datetime.time(16)))
        self.assertEqual(HorarioLaboral.objects.count(), 1)

    def test_ruta_general_de_profesionales_vuelve_al_equipo(self):
        destino = f"{reverse('dashboard_jefatura')}#equipo"
        self.assertRedirects(self.client.get(reverse('gestion_profesionales')), destino)

    def test_muestra_siete_dias_aunque_el_profesional_no_tenga_turnos(self):
        profesional = self.crear_profesional()
        ficha = self.client.get(reverse('administrar_profesional', args=[profesional.pk]))
        self.assertContains(ficha, 'data-atiende', count=7)
        self.assertContains(ficha, 'data-horas-dia hidden', count=7)
        self.assertNotContains(ficha, 'Este profesional todavía no tiene turnos asignados')

    def test_guardado_semanal_descarta_borradores_de_dias_que_no_atienden(self):
        profesional = self.crear_profesional()
        anterior = self.crear_horario(profesional, dia_semana=0)
        url = reverse('guardar_turnos_profesional', args=[profesional.pk])
        dias = [{'dia': dia, 'atiende': False, 'turnos': []} for dia in range(7)]
        turno_nuevo = {'id': '', 'sucursal_id': str(self.sucursal.pk), 'hora_inicio': '09:00', 'hora_fin': '11:00'}
        dias[1]['turnos'] = [turno_nuevo]
        dias[2].update(atiende=True, turnos=[turno_nuevo])

        respuesta = self.client.post(url, {'semana_horaria': json.dumps(dias),
                                           'version_horaria': version_de_horarios(profesional.horarios.all())})
        self.assertEqual(respuesta.json(), {'guardado': True})
        self.assertFalse(profesional.horarios.filter(dia_semana=1).exists())
        activo = profesional.horarios.get(activo=True)
        self.assertEqual((activo.dia_semana, activo.hora_inicio, activo.hora_fin),
                         (2, datetime.time(9), datetime.time(11)))
        anterior.refresh_from_db()
        self.assertFalse(anterior.activo)

    def test_dia_activo_exige_turno_de_dos_horas_y_termino_posterior(self):
        profesional = self.crear_profesional()
        url = reverse('guardar_turnos_profesional', args=[profesional.pk])
        dias = [{'dia': dia, 'atiende': dia == 0, 'turnos': []} for dia in range(7)]
        turno = {'id': '', 'sucursal_id': str(self.sucursal.pk), 'hora_inicio': '09:00', 'hora_fin': '10:59'}
        for turnos, mensaje in [
            ([], 'al menos un turno'),
            ([{**turno, 'hora_fin': '08:59'}], 'posterior a la hora de inicio'),
            ([turno], 'al menos 2 horas'),
        ]:
            with self.subTest(mensaje=mensaje):
                dias[0]['turnos'] = turnos
                respuesta = self.client.post(url, {'semana_horaria': json.dumps(dias),
                                                   'version_horaria': version_de_horarios([])})
                self.assertEqual(respuesta.status_code, 400)
                self.assertIn(mensaje, respuesta.json()['error'])
        self.assertFalse(profesional.horarios.exists())

    def test_guarda_varios_turnos_juntos_y_permite_intercambiarlos(self):
        prof = self.crear_profesional()
        lunes = self.crear_horario(prof, dia_semana=0)
        martes = self.crear_horario(prof, dia_semana=1)
        url = reverse('guardar_turnos_profesional', args=[prof.pk])
        datos = {'sucursal_id': str(self.sucursal.pk), 'hora_inicio': '09:00', 'hora_fin': '18:00'}
        cambios = [
            {**datos, 'horario_id': str(lunes.pk), 'dia_semana': '1'},
            {**datos, 'horario_id': str(martes.pk), 'dia_semana': '0'},
        ]
        self.assertEqual(self.client.post(url, {'cambios_horario': json.dumps(cambios)}).json(), {'guardado': True})
        lunes.refresh_from_db()
        martes.refresh_from_db()
        self.assertEqual((lunes.dia_semana, martes.dia_semana), (1, 0))

    def test_un_cambio_invalido_impide_guardar_todo_el_lote(self):
        prof = self.crear_profesional()
        primero = self.crear_horario(prof, dia_semana=0)
        segundo = self.crear_horario(prof, dia_semana=1)
        url = reverse('guardar_turnos_profesional', args=[prof.pk])
        datos = {'sucursal_id': str(self.sucursal.pk), 'hora_inicio': '10:00', 'hora_fin': '18:00'}
        cambios = [
            {**datos, 'horario_id': str(primero.pk), 'dia_semana': '0'},
            {**datos, 'horario_id': str(segundo.pk), 'dia_semana': '0'},
        ]
        respuesta = self.client.post(url, {'cambios_horario': json.dumps(cambios)})
        self.assertEqual(respuesta.status_code, 400)
        self.assertIn('Conflictos de agenda', respuesta.json()['error'])
        primero.refresh_from_db()
        segundo.refresh_from_db()
        self.assertEqual((primero.hora_inicio, segundo.dia_semana), (datetime.time(9), 1))

    def test_editar_turno_valida_rango_solapamiento_y_citas_existentes(self):
        prof = self.crear_profesional()
        cita = self.crear_cita(prof, self.crear_mascota(self.crear_dueno()))
        turno = prof.horarios.get()
        otro_turno = self.crear_horario(prof, dia_semana=cita.dia.weekday(), inicio='18:00', fin='20:00')
        url = reverse('editar_horario_profesional', args=[prof.pk, turno.pk])
        datos = {'action': 'editar_horario', 'sucursal_horario': self.sucursal.pk,
                 'dia_semana': str(cita.dia.weekday()), 'hora_inicio': '09:00'}
        for inicio, fin, mensaje in [
            ('09:00', '08:00', 'La hora de término debe ser posterior'),
            ('09:00', '19:00', 'Conflictos de agenda'),
            ('11:00', '17:00', 'citas próximas fuera del horario'),
        ]:
            with self.subTest(mensaje=mensaje):
                respuesta = self.client.post(url, {**datos, 'hora_inicio': inicio, 'hora_fin': fin})
                self.assertContains(respuesta, mensaje)
                turno.refresh_from_db()
                self.assertEqual((turno.hora_inicio, turno.hora_fin), (datetime.time(9), datetime.time(18)))
        self.assertTrue(HorarioLaboral.objects.filter(pk=otro_turno.pk).exists())

    def test_no_se_puede_editar_un_turno_desde_la_ficha_de_otro_profesional(self):
        prof = self.crear_profesional()
        otro = self.crear_profesional(username='vet2', rut='222222222')
        turno = self.crear_horario(otro)
        url = reverse('editar_horario_profesional', args=[prof.pk, turno.pk])
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.post(url, {'action': 'editar_horario'}).status_code, 404)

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
