from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TransactionTestCase

from clinica.models import Cita, Ficha, HorarioLaboral
from clinica.services import atencion, calificaciones, catalogo, mascotas, profesionales
from clinica.services.correlativos import CLAVE_CITAS, siguiente_correlativo
from clinica.services.errores import CitaYaCalificada, ErrorDeNegocio
from clinica.services.metricas import metricas_dashboard
from clinica.services.registro import registrar_cliente
from clinica.repositories.personas import correo_en_uso, profesional_con_rut

from .base import BaseTest, RUT_INVALIDO, RUT_VALIDO_1


class FichasTest(BaseTest):
    def test_n_ficha_es_correlativo(self):
        dueno = self.crear_dueno()
        _, primera = mascotas.registrar_mascota(dueno=dueno, nombre='A', especie='Gato', fec_nac='2020-01-01')
        _, segunda = mascotas.registrar_mascota(dueno=dueno, nombre='B', especie='Gato', fec_nac='2020-01-01')
        # Con una secuencia nativa (PostgreSQL) el valor inicial depende de las pruebas previas.
        self.assertEqual(segunda, primera + 1)
        self.assertEqual(list(Ficha.objects.order_by('n_ficha').values_list('n_ficha', flat=True)), [primera, segunda])


class RegistroServicioTest(BaseTest):
    def datos(self, **cambios):
        datos = dict(rut=RUT_VALIDO_1, username='u', email='u@t.cl', password='x', direccion='d',
                     fono='+56911112222', primer_nombre='Ana', segundo_nombre='', primer_apellido='Paz',
                     segundo_apellido='')
        datos.update(cambios)
        return datos

    def test_crea_dueno(self):
        dueno = registrar_cliente(**self.datos())
        self.assertEqual((dueno.rut, dueno.nombre, dueno.user.username), ('111111111', 'Ana Paz', 'u'))

    def test_errores_de_negocio(self):
        with self.assertRaises(ErrorDeNegocio):
            registrar_cliente(**self.datos(rut=RUT_INVALIDO))
        with self.assertRaises(ErrorDeNegocio):
            registrar_cliente(**self.datos(primer_apellido=' '))
        self.assertEqual(User.objects.count(), 0)

    def test_valida_unicidad(self):
        self.crear_dueno(username='x', rut='123456785')
        self.assertTrue(correo_en_uso('X@test.cl'))
        self.assertFalse(correo_en_uso('otro@test.cl'))
        prof = self.crear_profesional(rut='111111111')
        self.assertEqual(profesional_con_rut('11.111.111-1'), prof)
        self.assertIsNone(profesional_con_rut('11.111.111-1', excluir_id=prof.id_profesional))


class ProfesionalesServicioTest(BaseTest):
    def test_horas_semanales(self):
        prof = self.crear_profesional()
        self.crear_horario(prof, 0, '09:00', '13:00')
        self.crear_horario(prof, 1, '10:00', '12:30')
        self.assertEqual(profesionales.horas_semanales(HorarioLaboral.objects.all()), 6.5)
        self.assertEqual(profesionales.horas_semanales([]), 0)

    def test_quitar_horario_inexistente(self):
        import uuid
        with self.assertRaises(ErrorDeNegocio):
            profesionales.quitar_horario(self.crear_profesional(), uuid.uuid4())


class OtrosServiciosTest(BaseTest):
    def test_catalogo(self):
        self.assertEqual(catalogo.crear_cargo(' Jefatura '), ('Jefatura', True))
        self.assertEqual(catalogo.crear_cargo('jefatura'), ('jefatura', False))
        self.assertEqual(catalogo.crear_servicio('Baño canino', 5000, 20), ('Baño canino', True))
        self.assertEqual(catalogo.crear_servicio('baño canino', 1, 1), ('baño canino', False))
        id_bano = catalogo.Servicio.objects.get(descripcion='Baño canino').id_servicio
        self.assertEqual(catalogo.eliminar_servicio(id_bano), 'Baño canino')

    def test_eliminar_servicio_con_historial_esta_protegido(self):
        self.crear_cita(self.crear_profesional(), self.crear_mascota(self.crear_dueno()))
        with self.assertRaises(ProtectedError):
            catalogo.eliminar_servicio(self.servicio.id_servicio)

    def test_calificaciones(self):
        dueno = self.crear_dueno()
        cita = self.crear_cita(self.crear_profesional(), self.crear_mascota(dueno), con_entrada=True)
        with self.assertRaises(ValidationError):
            calificaciones.calificar_cita(dueno=dueno, cita_id=cita.id_cita, estrellas='9', comentario='')
        with self.assertRaises(ValueError):
            calificaciones.calificar_cita(dueno=dueno, cita_id=cita.id_cita, estrellas='x', comentario='')
        calificaciones.calificar_cita(dueno=dueno, cita_id=cita.id_cita, estrellas='4', comentario='')
        with self.assertRaises(CitaYaCalificada):
            calificaciones.calificar_cita(dueno=dueno, cita_id=cita.id_cita, estrellas='4', comentario='')

    def test_clinica(self):
        import datetime
        prof = self.crear_profesional()
        cita = self.crear_cita(prof, self.crear_mascota(self.crear_dueno()), dia=datetime.date.today())
        self.assertIsNone(atencion.obtener_entrada(cita))
        self.assertTrue(atencion.puede_editar_atencion(cita))
        _, creada = atencion.guardar_atencion(cita, 'a')
        self.assertTrue(creada)
        _, creada = atencion.guardar_atencion(cita, 'b')
        self.assertFalse(creada)

    def test_metricas_sin_datos(self):
        import datetime
        datos = metricas_dashboard(datetime.date.today())
        self.assertEqual(datos['recaudacion_mes'], 0)


class CorrelativosTest(BaseTest):
    def test_serie_vacia_y_con_datos(self):
        self.assertEqual(siguiente_correlativo(Cita, 'n_cita', CLAVE_CITAS), 1)
        self.crear_cita(self.crear_profesional(), self.crear_mascota(self.crear_dueno()), n_cita=5)
        self.assertEqual(siguiente_correlativo(Cita, 'n_cita', CLAVE_CITAS), 6)


class CorrelativosSinTransaccionTest(TransactionTestCase):
    def test_exige_transaccion_activa(self):
        with self.assertRaises(RuntimeError):
            siguiente_correlativo(Cita, 'n_cita', CLAVE_CITAS)
