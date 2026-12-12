from django.urls import reverse

from .base import BaseTest


class LimiteDePeticionesTest(BaseTest):
    def test_login_se_bloquea_tras_10_intentos_por_ip(self):
        url = reverse('login')
        for _ in range(10):
            self.assertEqual(self.client.post(url, {'username': 'x', 'password': 'mala'}).status_code, 200)
        respuesta = self.client.post(url, {'username': 'x', 'password': 'mala'})
        self.assertEqual(respuesta.status_code, 429)
        self.assertEqual(respuesta['Retry-After'], '300')
        self.assertEqual(self.client.get(url).status_code, 200)  # GET no se cuenta

    def test_login_valido_funciona_dentro_del_limite(self):
        dueno = self.crear_dueno(username='ok')
        dueno.user.set_password('Clave-123')
        dueno.user.save()
        respuesta = self.client.post(reverse('login'), {'username': 'ok', 'password': 'Clave-123'})
        self.assertEqual(respuesta.status_code, 302)

    def test_registro_se_bloquea_tras_10_envios(self):
        url = reverse('registro_cliente')
        for _ in range(10):
            self.assertEqual(self.client.post(url, {'rut': '1'}).status_code, 302)
        self.assertEqual(self.client.post(url, {'rut': '1'}).status_code, 429)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_api_publica_responde_429_en_json(self):
        url = reverse('api_validar_cliente')
        for _ in range(60):
            self.assertEqual(self.client.get(url, {'username': 'a'}).status_code, 200)
        respuesta = self.client.get(url, {'username': 'a'})
        self.assertEqual(respuesta.status_code, 429)
        self.assertIn('error', respuesta.json())

    def test_los_limites_son_por_ip(self):
        url = reverse('api_validar_cliente')
        for _ in range(61):
            self.client.get(url, REMOTE_ADDR='10.0.0.1')
        self.assertEqual(self.client.get(url, REMOTE_ADDR='10.0.0.1').status_code, 429)
        self.assertEqual(self.client.get(url, REMOTE_ADDR='10.0.0.2').status_code, 200)
