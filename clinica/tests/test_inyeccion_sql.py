"""Protección contra inyección SQL: cargas maliciosas en cada entrada y vigilancia del código."""
import ast
import uuid
from pathlib import Path

from django.contrib.auth.models import User
from django.db import connection
from django.test import SimpleTestCase
from django.urls import reverse

from clinica.models import Cargo, Dueno, Mascota, Profesional, Servicio

from .base import BaseTest

RAIZ = Path(__file__).resolve().parent.parent

CARGAS = [
    "' OR '1'='1",
    "'; DROP TABLE clinica_mascota; --",
    "1; DELETE FROM auth_user; --",
    "' UNION SELECT username, password FROM auth_user --",
    "%' OR 1=1 --",
    "\" OR \"\"=\"",
    "admin'--",
]


class CargasMaliciosasTest(BaseTest):
    """Cada entrada recibe las cargas: nunca debe haber 500, fuga de datos ni pérdida de tablas."""

    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno(username='victima', rut='123456785')
        self.mascota = self.crear_mascota(self.dueno, 'Firulais')
        self.cita = self.crear_cita(self.prof, self.mascota, n_cita=1, con_entrada=True)
        self.jefe = self.crear_jefe()
        self.estado_inicial = self.estado()

    def estado(self):
        return (User.objects.count(), Dueno.objects.count(), Mascota.objects.count(),
                Profesional.objects.count(), Cargo.objects.count(), Servicio.objects.count())

    def verificar_integridad(self):
        self.assertEqual(self.estado(), self.estado_inicial, 'La carga modificó datos')
        tablas = connection.introspection.table_names()
        for tabla in ('clinica_mascota', 'auth_user', 'clinica_dueno', 'clinica_cita'):
            self.assertIn(tabla, tablas)

    def test_apis_publicas(self):
        for carga in CARGAS:
            with self.subTest(carga=carga):
                datos = self.client.get(reverse('api_validar_cliente'),
                                        {'username': carga, 'email': carga, 'rut': carga})
                self.assertEqual(datos.status_code, 200)
                self.assertEqual(datos.json(), {'username_usado': False, 'rut_usado': False, 'email_usado': False})
                for ruta, parametros in [('api_servicios_por_sucursal', {'sucursal_id': carga}),
                                         ('api_profesionales_por_servicio', {'servicio_id': carga, 'sucursal_id': carga})]:
                    self.assertEqual(self.client.get(reverse(ruta), parametros).status_code, 400)
        self.verificar_integridad()

    def test_apis_de_intranet(self):
        self.client.force_login(self.prof.user)
        for carga in CARGAS:
            with self.subTest(carga=carga):
                respuesta = self.client.get(reverse('api_buscar_dueno'), {'rut': carga + '123456'})
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(respuesta.json()['resultados'], [])
        self.client.force_login(self.jefe)
        for carga in CARGAS:
            with self.subTest(carga=carga):
                url = reverse('api_validar_profesional')
                datos = self.client.get(url, {'username': carga, 'rut': carga}).json()
                self.assertFalse(datos['username_usado'] or datos['rut_usado'])
                self.assertEqual(self.client.get(url, {'exclude_id': carga}).status_code, 400)
        self.verificar_integridad()

    def test_buscador_de_pacientes_no_devuelve_todo(self):
        self.client.force_login(self.prof.user)
        for carga in CARGAS:
            with self.subTest(carga=carga):
                respuesta = self.client.get(reverse('buscador_pacientes'), {'q': carga},
                                            headers={'X-Requested-With': 'XMLHttpRequest'})
                self.assertEqual(respuesta.status_code, 200)
                self.assertEqual(respuesta.json()['resultados'], [])
        self.verificar_integridad()

    def test_login_y_registro(self):
        for carga in CARGAS:
            with self.subTest(carga=carga):
                login = self.client.post(reverse('login'), {'username': carga, 'password': carga})
                self.assertEqual(login.status_code, 200)
                self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(self.estado(), self.estado_inicial)
        # Registro: ningún dato malicioso crea cuentas ni rompe la vista
        from django.core.cache import cache
        for carga in CARGAS:
            cache.clear()
            with self.subTest(carga=carga):
                respuesta = self.client.post(reverse('registro_cliente'), {
                    'rut': carga, 'username': carga, 'email': carga, 'password': carga,
                    'direccion': carga, 'fono': carga, 'primer_nombre': carga, 'primer_apellido': carga})
                self.assertIn(respuesta.status_code, (200, 302))
        self.verificar_integridad()

    def test_formularios_de_intranet(self):
        self.client.force_login(self.prof.user)
        for carga in CARGAS:
            with self.subTest(carga=carga):
                self.client.post(reverse('agregar_mascota_vet'),
                                 {'rut_dueno': carga, 'nombre': carga, 'especie': carga, 'fec_nac': carga})
                self.client.post(reverse('atender_cita', args=[self.cita.id_cita]),
                                 {'action': 'agregar_enfermedad', 'enfermedad_id': carga})
        self.client.force_login(self.jefe)
        for carga in CARGAS:
            with self.subTest(carga=carga):
                self.client.post(reverse('dashboard_jefatura'),
                                 {'action': 'eliminar_servicio', 'servicio_id': carga})
                self.client.post(reverse('administrar_profesional', args=[self.prof.id_profesional]),
                                 {'action': 'quitar_horario', 'horario_id': str(uuid.uuid4())})
        self.assertEqual(Mascota.objects.count(), 1)
        self.assertEqual(Servicio.objects.count(), 1)
        tablas = connection.introspection.table_names()
        self.assertIn('clinica_mascota', tablas)
        self.assertIn('auth_user', tablas)


class CodigoSinSqlInseguroTest(SimpleTestCase):
    """Vigila que no se introduzca SQL armado con texto del usuario."""

    def archivos(self):
        return [a for a in sorted(RAIZ.rglob('*.py'))
                if 'tests' not in a.parts and 'migrations' not in a.parts]

    def test_sin_api_de_sql_crudo(self):
        prohibidos = {'raw', 'extra', 'RawSQL'}
        violaciones = []
        for archivo in self.archivos():
            for nodo in ast.walk(ast.parse(archivo.read_text())):
                nombre = nodo.attr if isinstance(nodo, ast.Attribute) else getattr(nodo, 'id', None)
                if nombre in prohibidos:
                    violaciones.append(f"{archivo.relative_to(RAIZ)}:{nodo.lineno} usa {nombre}")
        self.assertEqual(violaciones, [])

    def test_cursor_execute_solo_con_texto_literal_y_parametros(self):
        violaciones = []
        for archivo in self.archivos():
            for nodo in ast.walk(ast.parse(archivo.read_text())):
                if (isinstance(nodo, ast.Call) and isinstance(nodo.func, ast.Attribute)
                        and nodo.func.attr == 'execute' and nodo.args):
                    sql = nodo.args[0]
                    if not (isinstance(sql, ast.Constant) and isinstance(sql.value, str)):
                        violaciones.append(f"{archivo.relative_to(RAIZ)}:{nodo.lineno} SQL no literal")
        self.assertEqual(violaciones, [])

    def test_plantillas_sin_marcado_html_inseguro(self):
        violaciones = []
        for plantilla in sorted((RAIZ / 'templates').rglob('*.html')):
            texto = plantilla.read_text()
            if '|safe' in texto or 'mark_safe' in texto or '{% autoescape off' in texto:
                violaciones.append(str(plantilla.relative_to(RAIZ)))
        self.assertEqual(violaciones, [])
