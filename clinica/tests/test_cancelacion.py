import datetime

from django.urls import reverse
from django.utils import timezone

from clinica.models import Cita

from .base import BaseTest


class CancelarCitaTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.cita = self.crear_cita(self.prof, self.crear_mascota(self.dueno))
        self.client.force_login(self.dueno.user)

    def cancelar(self, cita=None):
        return self.client.post(reverse('cancelar_cita'), {'cita_id': (cita or self.cita).id_cita})

    def test_cancela_cita_futura_y_libera_el_bloque(self):
        respuesta = self.cancelar()
        self.assertRedirects(respuesta, reverse('proximas_citas'), fetch_redirect_response=False)
        self.assertFalse(Cita.objects.exists())
        self.assertTrue(any('cancelada' in m for m in self.mensajes(respuesta)))

    def test_no_cancela_cita_ajena(self):
        otra = self.crear_dueno('cli2', '111111111')
        ajena = self.crear_cita(self.prof, self.crear_mascota(otra, 'Ajena'), hora='12:00', n_cita=2)
        self.cancelar(ajena)
        self.assertTrue(Cita.objects.filter(pk=ajena.pk).exists())

    def test_no_cancela_cita_atendida(self):
        atendida = self.crear_cita(self.prof, self.cita.mascota, hora='12:00', n_cita=2, con_entrada=True)
        respuesta = self.cancelar(atendida)
        self.assertTrue(Cita.objects.filter(pk=atendida.pk).exists())
        self.assertTrue(any('atendida' in m for m in self.mensajes(respuesta)))

    def test_no_cancela_cita_que_ya_comenzo(self):
        Cita.objects.filter(pk=self.cita.pk).update(dia=timezone.localdate() - datetime.timedelta(days=1))
        respuesta = self.cancelar()
        self.assertTrue(Cita.objects.filter(pk=self.cita.pk).exists())
        self.assertTrue(any('ya comenzó' in m for m in self.mensajes(respuesta)))

    def test_solo_acepta_post(self):
        self.assertEqual(self.client.get(reverse('cancelar_cita')).status_code, 405)

    def test_identificador_invalido_no_falla(self):
        respuesta = self.client.post(reverse('cancelar_cita'), {'cita_id': 'x'})
        self.assertRedirects(respuesta, reverse('proximas_citas'), fetch_redirect_response=False)

    def test_boton_visible_en_proximas_citas(self):
        self.assertContains(self.client.get(reverse('proximas_citas')), 'Cancelar cita')
