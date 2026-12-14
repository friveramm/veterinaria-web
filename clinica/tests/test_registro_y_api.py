from unittest import mock

from django.contrib.auth.models import User
from django.urls import reverse

from clinica.models import Dueno

from .base import BaseTest, RUT_INVALIDO, RUT_VALIDO_1, RUT_VALIDO_2


def datos_registro(**cambios):
    datos = {
        'rut': RUT_VALIDO_1, 'username': 'nuevo', 'email': 'nuevo@test.cl',
        'password': 'Clave-segura-123', 'direccion': 'Calle 5', 'fono': '+56911112222',
        'primer_nombre': 'Ana', 'segundo_nombre': 'Maria',
        'primer_apellido': 'Perez', 'segundo_apellido': 'Soto',
    }
    datos.update(cambios)
    return datos


class RegistroClienteTest(BaseTest):
    url = '/registrarse/'

    def test_registro_exitoso_crea_usuario_y_dueno(self):
        respuesta = self.client.post(self.url, datos_registro())
        self.assertRedirects(respuesta, self.url, fetch_redirect_response=False)
        respuesta = self.client.get(self.url)
        self.assertTrue(respuesta.context['registro_exitoso'])
        self.assertEqual(respuesta.context['nombre_usuario'], 'Ana')
        self.assertContains(
            respuesta,
            f'<div class="display-3 fw-bold text-primary" id="contador" '
            f'data-url-login="{reverse("login")}">5</div>',
            html=True,
        )
        dueno = Dueno.objects.get(user__username='nuevo')
        self.assertEqual(dueno.rut, '111111111')
        self.assertEqual(dueno.nombre, 'Ana Maria Perez Soto')
        self.assertEqual(dueno.user.first_name, 'Ana Maria')
        self.assertEqual(dueno.user.last_name, 'Perez Soto')
        self.assertTrue(dueno.user.check_password('Clave-segura-123'))
        self.assertNotContains(self.client.get(self.url), 'data-url-login')
        self.assertEqual(User.objects.filter(username='nuevo').count(), 1)

    def assert_rechazado(self, datos, fragmento):
        respuesta = self.client.post(self.url, datos)
        self.assertRedirects(respuesta, self.url, fetch_redirect_response=False)
        self.assertTrue(any(fragmento in m for m in self.mensajes(respuesta)))

    def test_rut_invalido(self):
        self.assert_rechazado(datos_registro(rut=RUT_INVALIDO), 'RUT ingresado no es válido')
        self.assertFalse(User.objects.filter(username='nuevo').exists())

    def test_nombre_y_apellido_obligatorios(self):
        self.assert_rechazado(datos_registro(primer_nombre=''), 'obligatorios')
        self.assert_rechazado(datos_registro(primer_apellido='  '), 'obligatorios')
        self.assertFalse(User.objects.filter(username='nuevo').exists())

    def test_username_duplicado_sin_distinguir_mayusculas(self):
        self.crear_dueno(username='Nuevo', rut='123456785')
        self.assert_rechazado(datos_registro(), 'nombre de usuario ya está en uso')

    def test_correo_duplicado_en_usuario_o_dueno(self):
        self.crear_dueno(username='otro', rut='123456785')
        self.assert_rechazado(datos_registro(email='OTRO@test.cl'), 'correo electrónico ya está')

    def test_registro_rechaza_correo_sin_formato_valido(self):
        for correo in ('', 'ana', 'ana@dominio', 'ana..perez@dominio.cl'):
            with self.subTest(correo=correo):
                self.assert_rechazado(datos_registro(email=correo), 'correo electrónico válido')
        self.assertFalse(User.objects.filter(username='nuevo').exists())

    def test_restablecimiento_rechaza_correo_invalido_en_linea(self):
        url = reverse('password_reset')
        respuesta = self.client.post(url, {'email': 'ana@dominio'})
        self.assertContains(respuesta, 'Ingresa un correo electrónico válido.')
        self.assertContains(respuesta, 'class="form-control is-invalid"')

    def test_rut_duplicado(self):
        self.crear_dueno(username='otro', rut='111111111')
        self.assert_rechazado(datos_registro(), 'RUT ya se encuentra registrado')
        self.assertFalse(User.objects.filter(username='nuevo').exists())

    def test_usuario_autenticado_es_redirigido(self):
        self.client.force_login(self.crear_dueno().user)
        respuesta = self.client.get(self.url)
        self.assertRedirects(respuesta, reverse('redireccionar_por_rol'), fetch_redirect_response=False)


class ApiValidacionTest(BaseTest):
    def test_validar_cliente(self):
        self.crear_dueno(username='ocupado', rut='123456785')
        url = reverse('api_validar_cliente')
        datos = self.client.get(url, {
            'username': 'OCUPADO', 'email': 'ocupado@test.cl', 'rut': RUT_VALIDO_2}).json()
        self.assertEqual(datos, {'username_usado': True, 'rut_usado': True, 'email_usado': True})
        datos = self.client.get(url, {'username': 'libre', 'email': 'l@t.cl', 'rut': RUT_VALIDO_1}).json()
        self.assertEqual(datos, {'username_usado': False, 'rut_usado': False, 'email_usado': False})
        self.assertEqual(self.client.get(url).json(),
                         {'username_usado': False, 'rut_usado': False, 'email_usado': False})

    def test_validar_profesional_y_exclusion_propia(self):
        prof = self.crear_profesional(username='vet1', rut='111111111')
        self.client.force_login(self.crear_jefe())
        url = reverse('api_validar_profesional')
        datos = self.client.get(url, {'username': 'VET1', 'rut': RUT_VALIDO_1}).json()
        self.assertEqual(datos, {'username_usado': True, 'rut_usado': True, 'rut_dueno': prof.nombre})
        datos = self.client.get(url, {'rut': RUT_VALIDO_1, 'exclude_id': str(prof.id_profesional)}).json()
        self.assertFalse(datos['rut_usado'])

    def test_buscar_dueno_por_rut(self):
        self.crear_dueno(username='a', rut='123456785')
        self.client.force_login(self.crear_profesional().user)
        url = reverse('api_buscar_dueno')
        self.assertEqual(self.client.get(url, {'rut': '12.345'}).json(), {'resultados': []})
        resultados = self.client.get(url, {'rut': '12.345.678'}).json()['resultados']
        self.assertEqual(resultados, [{'rut_bd': '123456785', 'nombre': 'Cliente a'}])

    def test_servicios_por_sucursal(self):
        url = reverse('api_servicios_por_sucursal')
        self.assertEqual(self.client.get(url).status_code, 400)
        self.assertEqual(self.client.get(url, {'sucursal_id': 'no-es-uuid'}).status_code, 400)
        import uuid
        self.assertEqual(self.client.get(url, {'sucursal_id': str(uuid.uuid4())}).status_code, 404)
        respuesta = self.client.get(url, {'sucursal_id': str(self.sucursal.id_sucursal)})
        self.assertEqual(respuesta.status_code, 200)
        servicios = respuesta.json()['servicios']
        self.assertEqual(len(servicios), 1)
        self.assertEqual(servicios[0]['descripcion'], 'Consulta')
        self.assertEqual(servicios[0]['id'], str(self.servicio.id_servicio))

    def test_profesionales_por_servicio_excluye_desvinculados(self):
        activo = self.crear_profesional(username='activo', rut='111111111')
        baja = self.crear_profesional(username='baja', rut='222222222')
        baja.user.is_active = False
        baja.user.save()
        url = reverse('api_profesionales_por_servicio')
        self.assertEqual(self.client.get(url).status_code, 400)
        respuesta = self.client.get(url, {'servicio_id': str(self.servicio.id_servicio),
                                          'sucursal_id': str(self.sucursal.id_sucursal)})
        ids = [p['id'] for p in respuesta.json()['profesionales']]
        self.assertEqual(ids, [str(activo.id_profesional)])

    def test_error_inesperado_no_filtra_detalles(self):
        with mock.patch('clinica.views.api.catalogos.obtener_sucursal', side_effect=RuntimeError('clave-secreta-interna')), \
                self.assertLogs('clinica.views.api', 'ERROR'):
            respuesta = self.client.get(reverse('api_servicios_por_sucursal'), {'sucursal_id': 'x'})
        self.assertEqual(respuesta.status_code, 500)
        self.assertNotIn('clave-secreta-interna', respuesta.content.decode())


class ValidacionDeLongitudesTest(BaseTest):
    def test_registro_rechaza_textos_demasiado_largos(self):
        respuesta = self.client.post('/registrarse/', datos_registro(direccion='x' * 500))
        self.assertRedirects(respuesta, '/registrarse/', fetch_redirect_response=False)
        self.assertTrue(any('demasiado largo' in m for m in self.mensajes(respuesta)))
        self.assertFalse(User.objects.filter(username='nuevo').exists())

    def test_mascota_rechaza_nombre_demasiado_largo(self):
        self.client.force_login(self.crear_dueno().user)
        respuesta = self.client.post(reverse('agregar_mascota_cliente'), {
            'nombre': 'x' * 200, 'especie': 'Perro', 'fec_nac': '2020-01-01'})
        self.assertTrue(any('demasiado largo' in m for m in self.mensajes(respuesta)))
