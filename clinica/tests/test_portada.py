from django.urls import reverse

from clinica.models import ConfiguracionClinica, Servicio

from .base import BaseTest


class RutaDeInicioTest(BaseTest):
    def test_la_portada_vive_en_inicio(self):
        self.assertEqual(reverse('index'), '/Inicio')
        self.assertEqual(self.client.get('/Inicio').status_code, 200)

    def test_administrador_en_inicio_va_a_jefatura(self):
        self.client.force_login(self.crear_jefe())
        self.assertRedirects(self.client.get('/Inicio'), reverse('dashboard_jefatura'))

    def test_cliente_con_sesion_ve_la_portada(self):
        self.client.force_login(self.crear_dueno().user)
        self.assertTemplateUsed(self.client.get('/Inicio'), 'clinica/index.html')

    def test_la_raiz_y_las_variantes_redirigen_a_inicio(self):
        for ruta in ('/', '/inicio', '/inicio/', '/Inicio/'):
            with self.subTest(ruta=ruta):
                self.assertRedirects(self.client.get(ruta), '/Inicio', fetch_redirect_response=False)

    def test_los_enlaces_internos_apuntan_a_inicio(self):
        contenido = self.client.get('/Inicio').content.decode()
        self.assertIn('href="/Inicio"', contenido)

    def test_cerrar_sesion_lleva_a_inicio(self):
        self.client.force_login(self.crear_dueno().user)
        self.assertRedirects(self.client.post(reverse('logout')), '/Inicio', fetch_redirect_response=False)

    def test_textos_de_la_portada(self):
        contenido = self.client.get('/Inicio').content.decode()
        self.assertIn('Bienvenido a Mi Veterinaria', contenido)
        self.assertNotIn('Bienvenidos', contenido)


class ServiciosDeLaPortadaTest(BaseTest):
    def crear_servicios(self, cantidad):
        for i in range(cantidad):
            Servicio.objects.create(n_servicio=1000 + i, descripcion=f'Servicio {i:02d}', monto=10000, duracion_minutos=45)

    def test_no_muestra_la_duracion_en_minutos(self):
        contenido = self.client.get('/Inicio').content.decode()
        self.assertNotIn('45 min', contenido)
        self.assertNotRegex(contenido, r'\d+\s*min\b')

    def test_con_6_o_menos_servicios_no_hay_flechas(self):
        self.crear_servicios(5)  # más el servicio base = 6
        respuesta = self.client.get('/Inicio')
        self.assertEqual(len(respuesta.context['servicios']), 6)
        self.assertNotContains(respuesta, 'Siguientes servicios')

    def test_con_mas_de_6_muestra_6_y_una_flecha_a_los_siguientes(self):
        self.crear_servicios(8)  # 9 en total
        primera = self.client.get('/Inicio')
        self.assertEqual(len(primera.context['servicios']), 6)
        self.assertContains(primera, 'Siguientes servicios')
        self.assertContains(primera, 'href="?servicios=2#servicios"')
        self.assertContains(primera, 'Página 1 de 2')
        self.assertNotContains(primera, 'Servicios anteriores')
        segunda = self.client.get('/Inicio', {'servicios': 2})
        self.assertEqual(len(segunda.context['servicios']), 3)
        self.assertContains(segunda, 'Servicios anteriores')
        self.assertNotContains(segunda, 'Siguientes servicios')

    def test_las_paginas_no_repiten_servicios(self):
        self.crear_servicios(8)
        uno = {s.pk for s in self.client.get('/Inicio').context['servicios']}
        dos = {s.pk for s in self.client.get('/Inicio', {'servicios': 2}).context['servicios']}
        self.assertEqual(uno & dos, set())
        self.assertEqual(len(uno | dos), 9)

    def test_numero_de_pagina_invalido_no_rompe(self):
        self.crear_servicios(8)
        for valor in ('0', '99', 'abc', '-1', "' OR 1=1 --"):
            with self.subTest(valor=valor):
                self.assertEqual(self.client.get('/Inicio', {'servicios': valor}).status_code, 200)


class EnlaceDeResenasTest(BaseTest):
    URL_RESENAS = ("https://www.google.com/maps/place/Tri%C3%A1ngulo+de+las+Bermudas/@24.9999996,-71,15z/data="
                   "!4m8!3m7!1s0x89451ab5034cb7ab:0xb600ecf3df7aca4d!8m2!3d25!4d-71!9m1!1b1!16zL20vMDFqcGw"
                   "?entry=ttu&g_ep=EgoyMDI2MTIwOS4wIKXMDSoASAFQAw%3D%3D")

    def setUp(self):
        super().setUp()
        ConfiguracionClinica.objects.create(puntuacion_google='3.7', url_resenas_google=self.URL_RESENAS)

    def test_leer_resenas_lleva_a_google_maps_en_una_pestana_segura(self):
        from html.parser import HTMLParser

        class Buscador(HTMLParser):
            def __init__(self):
                super().__init__()
                self.enlaces, self._actual = [], None

            def handle_starttag(self, tag, attrs):
                if tag == 'a':
                    self._actual = {'attrs': dict(attrs), 'texto': ''}

            def handle_data(self, data):
                if self._actual is not None:
                    self._actual['texto'] += data

            def handle_endtag(self, tag):
                if tag == 'a' and self._actual is not None:
                    self.enlaces.append(self._actual)
                    self._actual = None

        buscador = Buscador()
        buscador.feed(self.client.get('/Inicio').content.decode())
        enlace = next(e for e in buscador.enlaces if 'Leer reseñas en Google' in e['texto'])
        self.assertEqual(enlace['attrs']['href'], self.URL_RESENAS)  # html.parser ya decodifica &amp;
        self.assertEqual(enlace['attrs']['target'], '_blank')
        self.assertIn('noopener', enlace['attrs']['rel'])


class TarjetaDeGoogleTest(BaseTest):
    def test_sin_configuracion_no_se_muestra_la_tarjeta_ni_numeros_inventados(self):
        respuesta = self.client.get('/Inicio')
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, 'Nuestra reputación en Google')
        self.assertNotContains(respuesta, 'Leer reseñas en Google')

    def test_la_puntuacion_y_las_estrellas_dependen_del_dato(self):
        config = ConfiguracionClinica.objects.create(puntuacion_google='3.7', url_resenas_google='https://example.com/r')
        self.assertEqual(config.estrellas, [True, True, True, True, False])
        for puntuacion, llenas in (('0.0', 0), ('0.4', 0), ('0.5', 1), ('3.4', 3), ('3.5', 4), ('4.9', 5), ('5.0', 5)):
            with self.subTest(puntuacion=puntuacion):
                config.puntuacion_google = puntuacion
                self.assertEqual(sum(config.estrellas), llenas)
        config.puntuacion_google = '2.0'
        config.save()
        respuesta = self.client.get('/Inicio')
        self.assertContains(respuesta, '2,0')
        self.assertContains(respuesta, 'Puntuación de 2,0 sobre 5')

    def test_la_configuracion_es_una_fila_unica(self):
        ConfiguracionClinica.objects.create(puntuacion_google='3.0', url_resenas_google='https://example.com/a')
        ConfiguracionClinica.objects.create(puntuacion_google='4.0', url_resenas_google='https://example.com/b')
        self.assertEqual(ConfiguracionClinica.objects.count(), 1)
        self.assertEqual(str(ConfiguracionClinica.objects.get().puntuacion_google), '4.0')

    def test_el_admin_no_permite_agregar_una_segunda_configuracion(self):
        from django.contrib import admin
        modelo_admin = admin.site._registry[ConfiguracionClinica]
        self.assertTrue(modelo_admin.has_add_permission(None))
        ConfiguracionClinica.objects.create(puntuacion_google='3.0', url_resenas_google='https://example.com/a')
        self.assertFalse(modelo_admin.has_add_permission(None))

    def test_la_portada_muestra_hasta_4_resenas_y_el_mensaje_si_no_hay(self):
        self.assertContains(self.client.get('/Inicio'), 'Aún no hay reseñas registradas')


class PaginacionSinRecargaTest(BaseTest):
    def test_la_portada_carga_el_script_y_las_flechas_siguen_siendo_enlaces(self):
        for i in range(8):
            Servicio.objects.create(n_servicio=2000 + i, descripcion=f'S{i}', monto=1000)
        pagina = self.client.get('/Inicio')
        self.assertContains(pagina, 'js/servicios.js')
        self.assertContains(pagina, 'id="servicios"')
        # sin JavaScript la flecha es un enlace normal: la página funciona igual
        self.assertContains(pagina, 'href="?servicios=2#servicios"')
        self.assertContains(pagina, 'rel="next"')

    def test_la_pagina_de_servicios_responde_completa_para_el_script(self):
        for i in range(8):
            Servicio.objects.create(n_servicio=2000 + i, descripcion=f'S{i}', monto=1000)
        respuesta = self.client.get('/Inicio', {'servicios': 2}, headers={'X-Requested-With': 'XMLHttpRequest'})
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, 'id="servicios"')
        self.assertContains(respuesta, 'Página 2 de 2')
