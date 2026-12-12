import datetime

from django.core.exceptions import ValidationError

from clinica.models import Cita, DetalleCita, Mascota, Servicio

from .base import BaseTest


def hace_anios_y_meses(anios=0, meses=0):
    hoy = datetime.date.today()
    total = hoy.year * 12 + hoy.month - 1 - (anios * 12 + meses)
    return datetime.date(total // 12, total % 12 + 1, 1)


class EdadCalculadaTest(BaseTest):
    def edad(self, fecha):
        return Mascota(nombre='x', fec_nac=fecha).edad_calculada

    def test_formatos(self):
        self.assertEqual(self.edad(datetime.date.today()), 'Menos de 1 mes')
        self.assertEqual(self.edad(hace_anios_y_meses(meses=1)), '1 mes')
        self.assertEqual(self.edad(hace_anios_y_meses(meses=3)), '3 meses')
        self.assertEqual(self.edad(hace_anios_y_meses(anios=1)), '1 año')
        self.assertEqual(self.edad(hace_anios_y_meses(anios=2)), '2 años')
        self.assertEqual(self.edad(hace_anios_y_meses(anios=2, meses=3)), '2 años, 3 meses')
        self.assertEqual(self.edad(hace_anios_y_meses(anios=1, meses=1)), '1 año, 1 mes')

    def test_sin_fecha(self):
        self.assertEqual(self.edad(None), 'Desconocida')


class CamposTest(BaseTest):
    def test_rut_se_guarda_sin_formato(self):
        dueno = self.crear_dueno(rut='12.345.678-5')
        dueno.refresh_from_db()
        self.assertEqual(dueno.rut, '123456785')

    def test_rut_con_k_se_guarda_en_mayuscula(self):
        dueno = self.crear_dueno(rut='8.765.432-k')
        dueno.refresh_from_db()
        self.assertEqual(dueno.rut, '8765432K')


class ReglasDeCitaTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.mascota = self.crear_mascota(self.crear_dueno())

    def test_calcula_hora_fin_al_guardar(self):
        cita = self.crear_cita(self.prof, self.mascota, hora='10:00')
        self.assertEqual(cita.hora_fin, datetime.time(10, 30))

    def test_no_guarda_cita_sin_turno(self):
        with self.assertRaises(ValidationError):
            Cita.objects.create(
                n_cita=1, mascota=self.mascota, profesional=self.prof, sucursal=self.sucursal,
                dia=datetime.date.today() + datetime.timedelta(days=30), hora='10:00')

    def test_cita_no_choca_consigo_misma_al_editarse(self):
        cita = self.crear_cita(self.prof, self.mascota)
        cita.monto_total = 1
        cita.save()
        self.assertEqual(Cita.objects.get().monto_total, 1)

    def test_detalle_exige_servicio_de_profesional_y_sucursal(self):
        cita = self.crear_cita(self.prof, self.mascota)
        otro = Servicio.objects.create(n_servicio=300, descripcion='Otro', monto=1)
        with self.assertRaises(ValidationError):
            DetalleCita.objects.create(cita=cita, servicio=otro, monto_total=1)
        self.prof.servicios.add(otro)
        with self.assertRaises(ValidationError):
            DetalleCita.objects.create(cita=cita, servicio=otro, monto_total=1)
        self.sucursal.servicios.add(otro)
        DetalleCita.objects.create(cita=cita, servicio=otro, monto_total=1)
        self.assertEqual(cita.detalles.count(), 2)
