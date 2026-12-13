"""Las fixtures deben bastar para recorrer todo el sistema sin crear registros a mano."""
from django.contrib.auth.models import User
from django.test import TestCase, override_settings
from django.urls import reverse

from clinica.models import (
    Cita, ConfiguracionClinica, DetalleCita, Diagnostico, Dueno, EntradaCita, Feedback, Ficha, HorarioLaboral, Mascota, Profesional, Servicio,
)
from clinica.services.mascotas import registrar_mascota

CLAVE_DEMO = 'DemoClinica2026'
USUARIOS = ['dr_carlos', 'dr_maría', 'diego_cliente', 'camila_cliente', 'tomas_cliente', 'valentina_cliente']
HASHER_REAL = ['django.contrib.auth.hashers.PBKDF2PasswordHasher']  # las pruebas usan MD5 por velocidad


class FixturesDeDemostracionTest(TestCase):
    fixtures = ['catalogo_inicial', 'horarios', 'demo_clinico']

    def test_los_datos_cumplen_las_reglas_del_modelo(self):
        """Cada objeto pasa full_clean(): horarios del profesional, servicios de la sucursal, sin choques, etc."""
        for modelo in (ConfiguracionClinica, Servicio, HorarioLaboral, Profesional, Dueno, Mascota, Ficha, Cita, DetalleCita, EntradaCita, Diagnostico, Feedback):
            for objeto in modelo.objects.all():
                with self.subTest(modelo=modelo.__name__, objeto=str(objeto)):
                    objeto.full_clean()

    def test_los_usuarios_tienen_contrasena_de_demostracion(self):
        with override_settings(PASSWORD_HASHERS=HASHER_REAL):
            for usuario in USUARIOS:
                with self.subTest(usuario=usuario):
                    self.assertTrue(self.client.login(username=usuario, password=CLAVE_DEMO))
                    self.client.logout()

    def test_no_hay_superusuario_en_las_fixtures(self):
        self.assertFalse(User.objects.filter(is_superuser=True).exists())

    def test_cantidades_de_los_datos(self):
        self.assertEqual((Servicio.objects.count(), Profesional.objects.count(), Dueno.objects.count(),
                          Mascota.objects.count(), Ficha.objects.count(), Cita.objects.count(),
                          EntradaCita.objects.count(), Feedback.objects.count()), (8, 2, 4, 5, 5, 8, 6, 5))
        self.assertEqual(ConfiguracionClinica.objects.count(), 1)
        self.assertEqual(Mascota.objects.filter(ficha__isnull=True).count(), 0)

    def test_portada_con_paginacion_resenas_y_promedio(self):
        primera = self.client.get(reverse('index'))
        self.assertEqual(len(primera.context['servicios']), 6)
        self.assertContains(primera, 'Siguientes servicios')
        self.assertEqual(len(self.client.get(reverse('index'), {'servicios': 2}).context['servicios']), 2)
        self.assertEqual(primera.context['promedio_general'], 4.2)
        resenas = primera.context['feedbacks']
        self.assertEqual(len(resenas), 4)  # "Experiencias en nuestra Clínica" queda poblada
        self.assertEqual(len({r.cita.mascota.dueno_id for r in resenas}), 4)  # de cuatro clientes distintos
        self.assertEqual({r.n_estrellas for r in resenas}, {4, 5})  # variadas
        self.assertNotContains(primera, 'Aún no hay reseñas registradas')

    def test_la_tarjeta_de_google_sale_de_la_base_de_datos(self):
        respuesta = self.client.get(reverse('index'))
        config = respuesta.context['configuracion']
        self.assertEqual(str(config.puntuacion_google), '3.7')
        self.assertContains(respuesta, 'Nuestra reputación en Google')
        self.assertContains(respuesta, '3,7')  # formato es-CL
        self.assertContains(respuesta, config.url_resenas_google.replace('&', '&amp;'))
        config.puntuacion_google = '4.6'
        config.save()
        self.assertContains(self.client.get(reverse('index')), '4,6')

    def test_portal_del_cliente(self):
        self.client.force_login(User.objects.get(username='diego_cliente'))
        historial = self.client.get(reverse('historial_cliente'))
        self.assertEqual(len(historial.context['citas']), 2)
        self.assertContains(historial, 'data-bs-target="#modalFeedback"', count=1)  # solo la atención sin evaluar
        proximas = self.client.get(reverse('proximas_citas'))
        self.assertEqual([c.n_cita for c in proximas.context['citas']], [5])
        self.assertEqual(self.client.get(reverse('pagina_agendar')).context['mascotas'].count(), 1)
        self.client.force_login(User.objects.get(username='camila_cliente'))
        self.assertEqual(self.client.get(reverse('pagina_agendar')).context['mascotas'].count(), 2)
        self.assertEqual([c.n_cita for c in self.client.get(reverse('proximas_citas')).context['citas']], [6])

    def test_cada_cliente_solo_ve_lo_suyo(self):
        self.client.force_login(User.objects.get(username='camila_cliente'))
        citas = self.client.get(reverse('historial_cliente')).context['citas']
        self.assertEqual(sorted(c.n_cita for c in citas), [3, 4])

    def test_intranet_del_veterinario(self):
        self.client.force_login(User.objects.get(username='dr_carlos'))
        buscar = reverse('buscador_pacientes')
        self.assertEqual(len(self.client.get(buscar, {'q': 'Luna'}).context['resultados']), 1)
        self.assertEqual(len(self.client.get(buscar, {'q': '112223'}).context['resultados']), 2)  # por RUT de la dueña
        luna = Mascota.objects.get(nombre='Luna')
        expediente = self.client.get(reverse('historial_clinico', args=[luna.id_mascota]))
        self.assertEqual(len(expediente.context['historial']), 2)
        self.assertContains(expediente, 'Registrada el 10/11/2026')
        self.assertContains(expediente, 'Retirada el 10/11/2026')
        self.assertEqual(list(luna.enfermedades.values_list('descripcion', flat=True)), ['Otitis Externa'])
        atencion = self.client.get(reverse('atender_cita', args=[Cita.objects.get(n_cita=1).id_cita]))
        self.assertEqual(atencion.status_code, 200)
        self.assertFalse(atencion.context['puede_editar'])
        self.assertEqual(self.client.get(reverse('atender_cita', args=[Cita.objects.get(n_cita=2).id_cita])).status_code, 403)  # es de la Dra. Peña

    def test_jefatura_ve_el_ranking_y_los_catalogos(self):
        self.client.force_login(User.objects.create_superuser('jefe', 'j@t.cl', 'x'))
        respuesta = self.client.get(reverse('dashboard_jefatura'))
        self.assertEqual({p.nombre: p.num_citas for p in respuesta.context['ranking_profesionales']},
                         {'Dr. Carlos Mendoza': 4, 'Dra. María Peña': 4})
        self.assertEqual(len(respuesta.context['servicios']), 8)

    def test_se_puede_reservar_con_los_datos_de_la_fixture(self):
        from clinica.services.agendamiento import agendar_cita
        diego = Dueno.objects.get(rut='194567238')
        cita = agendar_cita(dueno=diego, mascota_id=Mascota.objects.get(nombre='Luna').id_mascota,
                            sucursal_id=Cita.objects.first().sucursal_id,
                            servicio_id=Servicio.objects.get(n_servicio=101).id_servicio,
                            profesional_id=Profesional.objects.get(user__username='dr_carlos').id_profesional,
                            dia='2030-06-03', hora='10:00')  # lunes
        self.assertEqual(cita.n_cita, 9)

    def test_nuevas_mascotas_continuan_la_numeracion_de_fichas(self):
        _, n_ficha = registrar_mascota(dueno=Dueno.objects.get(rut='194567238'), nombre='Nueva',
                                       especie='Canino', fec_nac='2024-01-01')
        self.assertEqual(n_ficha, 6)
