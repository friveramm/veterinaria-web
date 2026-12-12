from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from clinica.services.errores import mensaje_de_validacion
from clinica.utils.nombres import construir_nombres, construir_nombres_desde_post
from clinica.utils.rut import limpiar_rut, validar_rut


class RutTest(SimpleTestCase):
    def test_limpiar(self):
        self.assertEqual(limpiar_rut('12.345.678-5'), '123456785')
        self.assertEqual(limpiar_rut(' 8.765.432-k '), '8765432K')
        self.assertEqual(limpiar_rut(None), 'NONE')

    def test_validos(self):
        for rut in ['11.111.111-1', '12.345.678-5', '7.654.321-6', '8.765.432-K', '8765432k',
                    '10000013-K', '123456785']:
            with self.subTest(rut=rut):
                self.assertTrue(validar_rut(rut))

    def test_invalidos(self):
        for rut in ['11.111.111-2', '12.345.678-0', '', None, '1-9', 'abcdefgh-1', '1234567', 'K1111111-1']:
            with self.subTest(rut=rut):
                self.assertFalse(validar_rut(rut))

    def test_digito_verificador_cero_y_k(self):
        # 10.000.004: 4*2 + 1*3 = 11, múltiplo de 11 -> dígito verificador 0
        self.assertTrue(validar_rut('10.000.004-0'))
        self.assertFalse(validar_rut('10.000.004-K'))
        # 8.765.432: la suma deja resto 1 -> 11 - 1 = 10 -> dígito verificador K
        self.assertTrue(validar_rut('8.765.432-K'))
        self.assertFalse(validar_rut('8.765.432-0'))


class NombresTest(SimpleTestCase):
    def test_construir_nombres(self):
        self.assertEqual(construir_nombres(' Ana ', ' ', 'Perez', ' Soto'),
                         ('Ana', 'Perez Soto', 'Ana Perez Soto'))
        self.assertEqual(construir_nombres('Ana', 'Maria', 'Perez', ''),
                         ('Ana Maria', 'Perez', 'Ana Maria Perez'))

    def test_desde_post_con_campos_ausentes(self):
        self.assertEqual(construir_nombres_desde_post({'primer_nombre': 'Ana'}), ('Ana', '', 'Ana'))


class MensajeDeValidacionTest(SimpleTestCase):
    def test_mensaje_simple_y_por_campo(self):
        self.assertEqual(mensaje_de_validacion(ValidationError('Fallo general')), 'Fallo general')
        self.assertEqual(mensaje_de_validacion(ValidationError({'servicio': ['Mal servicio']})), 'Mal servicio')
