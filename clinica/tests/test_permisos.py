from django.contrib.auth.models import User
from django.urls import reverse

from .base import BaseTest


class PermisosPorRolTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.jefe = self.crear_jefe()

    def test_anonimo_es_enviado_al_login(self):
        urls = [
            reverse('pagina_agendar'), reverse('historial_cliente'), reverse('proximas_citas'),
            reverse('agregar_mascota_cliente'), reverse('mis_mascotas'), reverse('cancelar_cita'),
            reverse('dashboard_veterinario'), reverse('buscador_pacientes'),
            reverse('agregar_mascota_vet'), reverse('dashboard_jefatura'),
            reverse('crear_profesional'), reverse('api_buscar_dueno'),
            reverse('api_validar_profesional'), reverse('redireccionar_por_rol'),
        ]
        for url in urls:
            with self.subTest(url=url):
                respuesta = self.client.get(url)
                self.assertEqual(respuesta.status_code, 302)
                self.assertIn('/accounts/login/', respuesta['Location'])

    def test_dueno_no_accede_a_intranet(self):
        self.client.force_login(self.dueno.user)
        for nombre in ['dashboard_veterinario', 'buscador_pacientes', 'agregar_mascota_vet',
                       'api_buscar_dueno', 'dashboard_jefatura', 'crear_profesional',
                       'api_validar_profesional']:
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)

    def test_veterinario_no_accede_a_jefatura(self):
        self.client.force_login(self.prof.user)
        for nombre in ['dashboard_jefatura', 'crear_profesional', 'api_validar_profesional']:
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 403)

    def test_veterinario_en_portal_cliente_vuelve_a_su_dashboard(self):
        self.client.force_login(self.prof.user)
        for nombre in ['pagina_agendar', 'historial_cliente', 'proximas_citas',
                       'agregar_mascota_cliente']:
            with self.subTest(vista=nombre):
                respuesta = self.client.get(reverse(nombre))
                self.assertRedirects(respuesta, reverse('dashboard_veterinario'),
                                     fetch_redirect_response=False)

    def test_dueno_accede_a_su_portal(self):
        self.client.force_login(self.dueno.user)
        for nombre in ['pagina_agendar', 'historial_cliente', 'proximas_citas',
                       'agregar_mascota_cliente']:
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_veterinario_accede_a_su_intranet(self):
        self.client.force_login(self.prof.user)
        for nombre in ['dashboard_veterinario', 'buscador_pacientes', 'agregar_mascota_vet']:
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)

    def test_superusuario_accede_a_jefatura(self):
        self.client.force_login(self.jefe)
        for nombre in ['dashboard_jefatura', 'crear_profesional']:
            with self.subTest(vista=nombre):
                self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)


class RouterPorRolTest(BaseTest):
    def test_cada_rol_va_a_su_panel(self):
        casos = [
            (self.crear_jefe(), 'dashboard_jefatura'),
            (self.crear_profesional().user, 'dashboard_veterinario'),
            (self.crear_dueno().user, 'historial_cliente'),
            (User.objects.create_user('suelto', password='x'), 'index'),
        ]
        for usuario, destino in casos:
            with self.subTest(destino=destino):
                self.client.force_login(usuario)
                respuesta = self.client.get(reverse('redireccionar_por_rol'))
                self.assertRedirects(respuesta, reverse(destino), fetch_redirect_response=False)


class PaginasPublicasTest(BaseTest):
    def test_index_y_registro_son_publicos(self):
        self.assertEqual(self.client.get(reverse('index')).status_code, 200)
        self.assertEqual(self.client.get(reverse('registro_cliente')).status_code, 200)

    def test_404_personalizado(self):
        respuesta = self.client.get('/ruta-que-no-existe/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertTemplateUsed(respuesta, 'clinica/404.html')
        self.assertEqual(self.client.get(reverse('error_404_test')).status_code, 404)


class Pagina404PropiaTest(BaseTest):
    """La página 404 propia debe verse con DEBUG activado y desactivado, sin romper APPEND_SLASH."""

    def probar(self):
        for ruta in ['/prueba/', '/intranet/algo/inexistente/']:
            with self.subTest(ruta=ruta):
                respuesta = self.client.get(ruta)
                self.assertEqual(respuesta.status_code, 404)
                self.assertTemplateUsed(respuesta, 'clinica/404.html')
        sin_barra = self.client.get('/prueba', follow=True)
        self.assertEqual(sin_barra.status_code, 404)
        self.assertTemplateUsed(sin_barra, 'clinica/404.html')
        # Las rutas reales sin barra final siguen redirigiendo a su versión con barra
        self.assertRedirects(self.client.get('/agendar'), '/agendar/', status_code=301,
                             fetch_redirect_response=False)

    def test_con_debug_desactivado(self):
        with self.settings(DEBUG=False):
            self.probar()

    def test_con_debug_activado(self):
        with self.settings(DEBUG=True):
            self.probar()
