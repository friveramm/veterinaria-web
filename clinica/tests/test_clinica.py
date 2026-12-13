import datetime
import uuid

from django.urls import reverse
from django.utils import timezone

from clinica.models import Diagnostico, Enfermedad, EntradaCita, Feedback

from .base import BaseTest


class AtencionClinicaTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.mascota = self.crear_mascota(self.dueno)
        self.hoy = timezone.localdate()
        self.cita = self.crear_cita(self.prof, self.mascota, dia=self.hoy, n_cita=1)
        self.url = reverse('atender_cita', args=[self.cita.id_cita])
        self.client.force_login(self.prof.user)

    def test_otro_profesional_no_puede_atender(self):
        otro = self.crear_profesional(username='vet2', rut='222222222')
        self.client.force_login(otro.user)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_cita_inexistente_da_404(self):
        self.assertEqual(self.client.get(reverse('atender_cita', args=[uuid.uuid4()])).status_code, 404)

    def test_guarda_y_actualiza_la_atencion_el_mismo_dia(self):
        self.client.post(self.url, {'action': 'guardar_atencion', 'descripcion': 'Vacuna'})
        self.assertEqual(EntradaCita.objects.get().descripcion, 'Vacuna')
        self.client.post(self.url, {'action': 'guardar_atencion', 'descripcion': 'Vacuna y control'})
        self.assertEqual(EntradaCita.objects.get().descripcion, 'Vacuna y control')

    def test_no_permite_editar_atencion_de_dias_anteriores(self):
        pasada = self.crear_cita(self.prof, self.mascota, hora='11:00', n_cita=2,
                                 dia=self.hoy - datetime.timedelta(days=3), con_entrada=True)
        url = reverse('atender_cita', args=[pasada.id_cita])
        respuesta = self.client.post(url, {'action': 'guardar_atencion', 'descripcion': 'Cambio'})
        self.assertEqual(EntradaCita.objects.get(cita=pasada).descripcion, 'Control')
        self.assertTrue(any('plazo de modificación' in m for m in self.mensajes(respuesta)))

    def test_agregar_y_quitar_diagnostico(self):
        enfermedad = Enfermedad.objects.create(descripcion='Otitis')
        expediente = reverse('historial_clinico', args=[self.mascota.pk])
        self.client.post(self.url, {'action': 'agregar_enfermedad', 'enfermedad_id': enfermedad.pk})
        diagnostico = Diagnostico.objects.get()
        self.assertIsNone(diagnostico.registrado_en)
        self.assertFalse(self.mascota.enfermedades.exists())
        self.assertNotContains(self.client.get(expediente), 'Otitis')
        respuesta = self.client.get(self.url)
        self.assertContains(respuesta, 'Pendiente de guardar la ficha clínica')
        self.assertEqual(list(respuesta.context['enfermedades_disponibles']), [])
        self.client.post(self.url, {'action': 'guardar_atencion', 'descripcion': 'Control'})
        diagnostico.refresh_from_db()
        self.assertIsNone(diagnostico.cita_pendiente_id)
        self.assertEqual(timezone.localdate(diagnostico.registrado_en), self.hoy)
        self.assertEqual(list(self.mascota.enfermedades.all()), [enfermedad])
        fecha = self.hoy.strftime('%d/%m/%Y')
        pagina_expediente = self.client.get(expediente)
        self.assertContains(pagina_expediente, f'Registrada el {fecha}')
        self.assertNotContains(pagina_expediente, 'aria-label="Retirar Otitis"')
        self.assertContains(self.client.get(self.url), 'aria-label="Retirar Otitis"')
        datos_retiro = {'action': 'quitar_enfermedad', 'enfermedad_id': enfermedad.pk, 'diagnostico_id': diagnostico.pk}
        self.assertEqual(self.client.post(expediente, datos_retiro).status_code, 403)
        diagnostico.refresh_from_db()
        self.assertIsNone(diagnostico.retirado_en)
        retiro = self.client.post(self.url, datos_retiro)
        self.assertEqual(self.mensajes(retiro), [])
        diagnostico.refresh_from_db()
        self.assertEqual(timezone.localdate(diagnostico.retirado_en), self.hoy)
        self.assertFalse(self.mascota.enfermedades.exists())
        for url in [self.url, expediente]:
            pagina = self.client.get(url)
            self.assertContains(pagina, f'Registrada el {fecha}')
            self.assertContains(pagina, f'Retirada el {fecha}')
            self.assertContains(pagina, 'Deshacer retiro de Otitis')

        datos = {'action': 'deshacer_retiro', 'diagnostico_id': diagnostico.pk}
        self.client.post(expediente, datos)
        self.client.post(expediente, datos)
        activo = Diagnostico.objects.get(retirado_en__isnull=True)
        self.assertEqual(activo.pk, diagnostico.pk)
        self.assertEqual(activo.registrado_en, diagnostico.registrado_en)
        self.assertEqual(list(self.mascota.enfermedades.all()), [enfermedad])
        self.assertEqual(Diagnostico.objects.count(), 1)
        self.assertNotContains(self.client.get(expediente), f'Retirada el {fecha}')
        self.assertNotContains(self.client.get(expediente), 'Deshacer retiro de Otitis')

    def test_oculta_retiro_ya_deshecho_por_version_anterior(self):
        enfermedad = Enfermedad.objects.create(descripcion='Otitis')
        self.mascota.enfermedades.add(enfermedad)
        Diagnostico.objects.create(mascota=self.mascota, enfermedad=enfermedad, retirado_en=timezone.now())
        Diagnostico.objects.create(mascota=self.mascota, enfermedad=enfermedad)
        for url in [self.url, reverse('historial_clinico', args=[self.mascota.pk])]:
            pagina = self.client.get(url)
            self.assertEqual(len(pagina.context['diagnosticos']), 1)
            self.assertNotContains(pagina, 'Retirada el')

    def test_descartar_pendiente_no_crea_un_retiro(self):
        enfermedad = Enfermedad.objects.create(descripcion='Otitis')
        self.client.post(self.url, {'action': 'agregar_enfermedad', 'enfermedad_id': enfermedad.pk})
        diagnostico = Diagnostico.objects.get()
        self.client.post(self.url, {'action': 'quitar_enfermedad', 'enfermedad_id': enfermedad.pk,
                                    'diagnostico_id': diagnostico.pk})
        self.client.post(self.url, {'action': 'guardar_atencion', 'descripcion': 'Control'})
        self.assertFalse(Diagnostico.objects.exists())

    def test_retiro_anterior_a_fechas_conserva_fecha_desconocida(self):
        enfermedad = Enfermedad.objects.create(descripcion='Otitis')
        self.mascota.enfermedades.add(enfermedad)
        expediente = reverse('historial_clinico', args=[self.mascota.pk])
        self.assertContains(self.client.get(expediente), 'Fecha de registro no disponible')
        self.client.post(self.url, {'action': 'guardar_atencion', 'descripcion': 'Control'})
        self.client.post(self.url, {'action': 'quitar_enfermedad', 'enfermedad_id': enfermedad.pk})
        retirado = Diagnostico.objects.get()
        self.assertIsNone(retirado.registrado_en)
        self.assertIsNotNone(retirado.retirado_en)
        self.client.post(self.url, {'action': 'agregar_enfermedad', 'enfermedad_id': enfermedad.pk})
        self.client.post(self.url, {'action': 'guardar_atencion', 'descripcion': 'Control'})
        self.assertEqual(Diagnostico.objects.count(), 2)
        self.assertTrue(Diagnostico.objects.filter(retirado_en__isnull=True, registrado_en__isnull=False).exists())

    def test_registra_una_sugerencia_del_catalogo_por_nombre(self):
        enfermedad = Enfermedad.objects.create(descripcion='Otitis Externa')
        pagina = self.client.get(self.url)
        self.assertContains(pagina, 'list="catalogo-patologias"')
        self.assertContains(pagina, '<option value="Otitis Externa"></option>', html=True)
        propuesta = self.client.post(self.url, {'action': 'agregar_enfermedad', 'patologia_catalogo': 'Otitis'})
        self.assertContains(propuesta, '«Otitis» no está en el catálogo.')
        self.assertFalse(Diagnostico.objects.exists())
        self.client.post(self.url, {'action': 'agregar_enfermedad', 'patologia_catalogo': 'Otitis Externa'})
        self.assertEqual(Diagnostico.objects.get(cita_pendiente=self.cita).enfermedad, enfermedad)
        self.assertFalse(self.mascota.enfermedades.exists())

    def test_propone_crear_catalogo_y_solo_agrega_al_confirmar(self):
        self.assertContains(self.client.get(self.url), 'Buscar en el catálogo')
        propuesta = self.client.post(self.url, {'action': 'agregar_enfermedad', 'patologia_catalogo': '  Alergia  estacional '})
        self.assertContains(propuesta, '¿Quieres crearla y agregarla a esta consulta?')
        self.assertContains(propuesta, 'value="Alergia estacional"')
        self.assertFalse(Enfermedad.objects.exists())
        self.assertFalse(Diagnostico.objects.exists())

        confirmacion = self.client.post(self.url, {'action': 'crear_enfermedad', 'nombre_patologia': 'Alergia estacional'})
        self.assertRedirects(confirmacion, self.url)
        pendiente = Diagnostico.objects.get(cita_pendiente=self.cita)
        self.assertEqual(pendiente.enfermedad.descripcion, 'Alergia estacional')
        self.assertIsNone(pendiente.registrado_en)
        self.assertFalse(self.mascota.enfermedades.exists())

    def test_crea_patologia_y_reutiliza_su_nombre_en_reintentos(self):
        for nombre in ['  Otitis   Externa  ', 'otitis externa']:
            respuesta = self.client.post(self.url, {'action': 'crear_enfermedad', 'nombre_patologia': nombre})
            self.assertRedirects(respuesta, self.url)
        enfermedad = Enfermedad.objects.get()
        self.assertEqual(enfermedad.descripcion, 'Otitis Externa')
        self.assertEqual(Diagnostico.objects.get(cita_pendiente=self.cita).enfermedad, enfermedad)
        self.assertFalse(self.mascota.enfermedades.exists())

    def test_rechaza_nombres_de_patologia_invalidos(self):
        for nombre in ['  ', 'x' * 101, 'Otitis\x00']:
            with self.subTest(nombre=nombre):
                respuesta = self.client.post(self.url, {'action': 'crear_enfermedad', 'nombre_patologia': nombre})
                self.assertTrue(any('nombre de patología válido' in mensaje for mensaje in self.mensajes(respuesta)))
        self.assertFalse(Enfermedad.objects.exists())

    def test_rechaza_crear_patologia_en_consulta_ajena_o_cerrada(self):
        datos = {'action': 'crear_enfermedad', 'nombre_patologia': 'Otitis Externa'}
        cerrada = self.crear_cita(self.prof, self.mascota, n_cita=2, con_entrada=True,
                                  dia=self.hoy - datetime.timedelta(days=1))
        url_cerrada = reverse('atender_cita', args=[cerrada.pk])
        self.assertNotContains(self.client.get(url_cerrada), 'Crear patología')
        self.assertEqual(self.client.post(url_cerrada, datos).status_code, 403)
        otro = self.crear_profesional(username='vet2', rut='222222222')
        self.client.force_login(otro.user)
        self.assertEqual(self.client.post(self.url, datos).status_code, 403)
        self.assertFalse(Enfermedad.objects.exists())

    def test_dashboard_muestra_solo_citas_de_hoy_del_profesional(self):
        self.crear_cita(self.prof, self.mascota, hora='12:00', n_cita=2,
                        dia=self.hoy + datetime.timedelta(days=1))
        respuesta = self.client.get(reverse('dashboard_veterinario'))
        self.assertEqual([c.n_cita for c in respuesta.context['citas']], [1])

    def test_buscador_html_y_ajax(self):
        url = reverse('buscador_pacientes')
        self.assertEqual(list(self.client.get(url).context['resultados']), [])
        respuesta = self.client.get(url, {'q': 'firu'}, headers={'X-Requested-With': 'XMLHttpRequest'})
        datos = respuesta.json()
        self.assertEqual(datos['query'], 'firu')
        self.assertEqual(datos['resultados'][0]['nombre'], 'Firulais')
        self.assertEqual(datos['resultados'][0]['dueno_rut'], '123456785')
        por_rut = self.client.get(url, {'q': '12345'}, headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(len(por_rut.json()['resultados']), 1)

    def test_historial_clinico_solo_citas_con_entrada_ordenadas(self):
        vieja = self.crear_cita(self.prof, self.mascota, hora='09:00', n_cita=2, con_entrada=True,
                                dia=self.hoy - datetime.timedelta(days=10))
        reciente = self.crear_cita(self.prof, self.mascota, hora='09:00', n_cita=3, con_entrada=True,
                                   dia=self.hoy - datetime.timedelta(days=2))
        respuesta = self.client.get(reverse('historial_clinico', args=[self.mascota.id_mascota]))
        self.assertEqual([c.pk for c in respuesta.context['historial']], [reciente.pk, vieja.pk])


class CalificacionClienteTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.mascota = self.crear_mascota(self.dueno)
        self.cita = self.crear_cita(self.prof, self.mascota, n_cita=1, con_entrada=True)
        self.client.force_login(self.dueno.user)
        self.url = reverse('historial_cliente')

    def calificar(self, estrellas='5', cita=None):
        return self.client.post(self.url, {
            'cita_id': str((cita or self.cita).id_cita), 'estrellas': estrellas, 'comentario': ' Bien '})

    def test_califica_una_vez(self):
        self.calificar('5')
        feedback = Feedback.objects.get()
        self.assertEqual((feedback.n_estrellas, feedback.descripcion), (5, 'Bien'))
        respuesta = self.calificar('1')
        self.assertEqual(Feedback.objects.get().n_estrellas, 5)
        self.assertTrue(any('ya fue calificada' in m for m in self.mensajes(respuesta)))

    def test_rechaza_estrellas_fuera_de_rango_o_con_formato_invalido(self):
        for valor in ['0', '6']:
            self.calificar(valor)
        respuesta = self.calificar('abc')
        self.assertEqual(Feedback.objects.count(), 0)
        self.assertTrue(any('formato' in m for m in self.mensajes(respuesta)))

    def test_no_califica_cita_ajena(self):
        otro = self.crear_dueno(username='otro', rut='111111111')
        ajena = self.crear_cita(self.prof, self.crear_mascota(otro, 'Ajena'), hora='11:00',
                                n_cita=2, con_entrada=True)
        self.calificar('5', cita=ajena)
        self.assertEqual(Feedback.objects.count(), 0)

    def test_lista_solo_citas_atendidas_propias(self):
        self.crear_cita(self.prof, self.mascota, hora='11:00', n_cita=2)
        respuesta = self.client.get(self.url)
        self.assertEqual([c.n_cita for c in respuesta.context['citas']], [1])

    def test_index_promedio_y_mejores_resenas(self):
        self.calificar('5')
        otra = self.crear_cita(self.prof, self.mascota, hora='11:00', n_cita=2, con_entrada=True)
        self.calificar('2', cita=otra)
        respuesta = self.client.get(reverse('index'))
        self.assertEqual(respuesta.context['promedio_general'], 3.5)
        self.assertEqual([f.n_estrellas for f in respuesta.context['feedbacks']], [5])
