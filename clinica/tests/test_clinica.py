import datetime
import uuid

from django.urls import reverse

from clinica.models import Enfermedad, EntradaCita, Feedback

from .base import BaseTest


class AtencionClinicaTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.mascota = self.crear_mascota(self.dueno)
        self.hoy = datetime.date.today()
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
        self.client.post(self.url, {'action': 'agregar_enfermedad', 'enfermedad_id': enfermedad.pk})
        self.assertEqual(list(self.mascota.enfermedades.all()), [enfermedad])
        respuesta = self.client.get(self.url)
        self.assertEqual(list(respuesta.context['enfermedades_disponibles']), [])
        self.client.post(self.url, {'action': 'quitar_enfermedad', 'enfermedad_id': enfermedad.pk})
        self.assertEqual(self.mascota.enfermedades.count(), 0)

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
