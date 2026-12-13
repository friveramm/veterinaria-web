from django.urls import reverse

from clinica.models import Diagnostico, Enfermedad, Ficha, Mascota

from .base import BaseTest


class MascotasTest(BaseTest):
    def datos(self, **cambios):
        datos = {'nombre': ' Rex ', 'especie': ' Perro ', 'fec_nac': '2021-05-04', 'n_chip': ''}
        datos.update(cambios)
        return datos

    def test_cliente_registra_mascota_con_ficha(self):
        dueno = self.crear_dueno()
        self.client.force_login(dueno.user)
        respuesta = self.client.post(reverse('agregar_mascota_cliente'), self.datos())
        self.assertRedirects(respuesta, reverse('historial_cliente'), fetch_redirect_response=False)
        mascota = Mascota.objects.get()
        self.assertEqual((mascota.nombre, mascota.especie, mascota.dueno, mascota.n_chip),
                         ('Rex', 'Perro', dueno, None))
        ficha = Ficha.objects.get()  # con secuencia nativa el número inicial depende de pruebas previas
        self.assertEqual(ficha.mascota, mascota)
        self.assertTrue(any(f'N° {ficha.n_ficha}' in m for m in self.mensajes(respuesta)))

    def test_chip_duplicado_no_crea_mascota_ni_ficha(self):
        dueno = self.crear_dueno()
        self.crear_mascota(dueno, 'Previa', n_chip='ABC')
        self.client.force_login(dueno.user)
        respuesta = self.client.post(reverse('agregar_mascota_cliente'), self.datos(n_chip='ABC'))
        self.assertEqual(Mascota.objects.count(), 1)
        self.assertEqual(Ficha.objects.count(), 0)
        self.assertTrue(any('chip' in m for m in self.mensajes(respuesta)))

    def test_veterinario_registra_paciente_por_rut_del_dueno(self):
        dueno = self.crear_dueno(rut='123456785')
        self.client.force_login(self.crear_profesional().user)
        respuesta = self.client.post(reverse('agregar_mascota_vet'),
                                     self.datos(rut_dueno='12.345.678-5'))
        self.assertRedirects(respuesta, reverse('buscador_pacientes'), fetch_redirect_response=False)
        self.assertEqual(Mascota.objects.get().dueno, dueno)
        self.assertEqual(Ficha.objects.count(), 1)

    def test_veterinario_con_rut_inexistente(self):
        self.client.force_login(self.crear_profesional().user)
        respuesta = self.client.post(reverse('agregar_mascota_vet'), self.datos(rut_dueno='9.999.999-9'))
        self.assertRedirects(respuesta, reverse('agregar_mascota_vet'), fetch_redirect_response=False)
        self.assertEqual(Mascota.objects.count(), 0)

    def test_rechaza_mascota_sin_datos_obligatorios(self):
        self.client.force_login(self.crear_dueno().user)
        respuesta = self.client.post(reverse('agregar_mascota_cliente'), self.datos(nombre='', fec_nac=''))
        self.assertEqual(Mascota.objects.count(), 0)
        self.assertTrue(any('obligatorios' in m for m in self.mensajes(respuesta)))


class FechaDeNacimientoTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.dueno = self.crear_dueno()

    def intentar(self, fecha):
        self.client.force_login(self.dueno.user)
        return self.client.post(reverse('agregar_mascota_cliente'),
                                {'nombre': 'Rex', 'especie': 'Perro', 'fec_nac': fecha})

    def test_rechaza_fechas_posteriores_a_hoy(self):
        import datetime
        manana = datetime.date.today() + datetime.timedelta(days=1)
        for fecha in (manana.isoformat(), '2999-01-01'):
            with self.subTest(fecha=fecha):
                respuesta = self.intentar(fecha)
                self.assertTrue(any('posterior a hoy' in m for m in self.mensajes(respuesta)))
                self.assertEqual(Mascota.objects.count(), 0)

    def test_acepta_hoy_y_fechas_pasadas(self):
        import datetime
        self.intentar(datetime.date.today().isoformat())
        self.intentar('2015-06-01')
        self.assertEqual(Mascota.objects.count(), 2)

    def test_rechaza_formato_de_fecha_invalido(self):
        respuesta = self.intentar('31-02-2020')
        self.assertTrue(any('no es válida' in m for m in self.mensajes(respuesta)))
        self.assertEqual(Mascota.objects.count(), 0)

    def test_el_veterinario_tampoco_puede_registrar_fechas_futuras(self):
        self.client.force_login(self.crear_profesional().user)
        respuesta = self.client.post(reverse('agregar_mascota_vet'), {
            'rut_dueno': '12.345.678-5', 'nombre': 'Luna', 'especie': 'Gato', 'fec_nac': '2999-01-01'})
        self.assertTrue(any('posterior a hoy' in m for m in self.mensajes(respuesta)))
        self.assertEqual(Mascota.objects.count(), 0)

    def test_los_formularios_limitan_la_fecha_en_el_navegador(self):
        import datetime
        self.client.force_login(self.dueno.user)
        self.assertContains(self.client.get(reverse('agregar_mascota_cliente')),
                            f'max="{datetime.date.today().isoformat()}"')
        self.client.force_login(self.crear_profesional().user)
        self.assertContains(self.client.get(reverse('agregar_mascota_vet')),
                            f'max="{datetime.date.today().isoformat()}"')

    def test_el_formulario_avisa_en_tiempo_real_y_usa_el_texto_acordado(self):
        self.client.force_login(self.dueno.user)
        pagina = self.client.get(reverse('agregar_mascota_cliente'))
        self.assertContains(pagina, 'id="fec-nac-feedback"')
        self.assertContains(pagina, 'js/fecha_nacimiento.js')
        self.assertContains(pagina, '>Inscribir</button>')
        self.assertNotContains(pagina, 'Guardar Registro')
        self.assertContains(pagina, 'Registrar Nueva Mascota')  # enlace del encabezado

    def test_el_formulario_del_veterinario_tambien_avisa_en_tiempo_real(self):
        self.client.force_login(self.crear_profesional().user)
        pagina = self.client.get(reverse('agregar_mascota_vet'))
        self.assertContains(pagina, 'id="fec-nac-feedback"')
        self.assertContains(pagina, 'js/fecha_nacimiento.js')


class MascotaRepetidaTest(BaseTest):
    """La identidad de una mascota es nombre + especie + fecha de nacimiento (dentro de un mismo dueño)."""

    def setUp(self):
        super().setUp()
        self.dueno = self.crear_dueno()
        self.client.force_login(self.dueno.user)
        self.url = reverse('agregar_mascota_cliente')

    def registrar(self, nombre='Yin', especie='Canino', fec_nac='2020-01-01'):
        return self.client.post(self.url, {'nombre': nombre, 'especie': especie, 'fec_nac': fec_nac})

    def test_rechaza_la_misma_mascota_sin_distinguir_mayusculas_ni_espacios(self):
        self.registrar()
        for nombre in ('Yin', 'yin', ' YIN '):
            with self.subTest(nombre=nombre):
                respuesta = self.registrar(nombre=nombre)
                self.assertTrue(any('Ya tienes registrada' in m and '01/01/2020' in m for m in self.mensajes(respuesta)))
        self.assertEqual(Mascota.objects.count(), 1)
        self.assertEqual(Ficha.objects.count(), 1)

    def test_permite_otra_mascota_con_el_mismo_nombre_si_cambia_la_fecha_o_la_especie(self):
        self.registrar()
        self.registrar(fec_nac='2024-03-10')  # misma especie y nombre, nació años después
        self.registrar(especie='Felino')      # mismo nombre y fecha, otra especie
        self.assertEqual(Mascota.objects.filter(nombre='Yin').count(), 3)

    def test_otro_dueno_puede_tener_una_mascota_igual(self):
        self.registrar()
        self.client.force_login(self.crear_dueno(username='otro', rut='111111111').user)
        self.registrar()
        self.assertEqual(Mascota.objects.count(), 2)

    def test_api_en_tiempo_real(self):
        self.registrar()
        api = reverse('api_validar_mascota')
        igual = {'nombre': 'yin', 'especie': 'Canino', 'fec_nac': '2020-01-01'}
        self.assertEqual(self.client.get(api, igual).json(), {'repetida': True})
        self.assertEqual(self.client.get(api, {**igual, 'fec_nac': '2021-01-01'}).json(), {'repetida': False})
        self.assertEqual(self.client.get(api, {**igual, 'especie': 'Felino'}).json(), {'repetida': False})
        self.assertEqual(self.client.get(api, {**igual, 'fec_nac': 'basura'}).json(), {'repetida': False})
        self.assertEqual(self.client.get(api, {'nombre': "' OR 1=1 --"}).json(), {'repetida': False})

    def test_api_solo_para_clientes(self):
        self.client.logout()
        self.assertEqual(self.client.get(reverse('api_validar_mascota')).status_code, 302)
        self.client.force_login(self.crear_profesional().user)
        self.assertEqual(self.client.get(reverse('api_validar_mascota')).status_code, 302)

    def test_el_formulario_incluye_el_aviso_y_la_proteccion_de_doble_envio(self):
        pagina = self.client.get(self.url)
        self.assertContains(pagina, 'id="nombre-feedback"')
        self.assertContains(pagina, 'data-url-validar')
        self.assertContains(pagina, 'js/validar_mascota.js')
        self.assertContains(pagina, 'js/formulario.js')
        self.assertContains(pagina, 'data-enviar-una-vez')


class MisMascotasTest(BaseTest):
    def test_lista_solo_las_mascotas_del_cliente(self):
        dueno, otro = self.crear_dueno(), self.crear_dueno('cli2', '111111111')
        self.crear_mascota(dueno, 'Rex')
        self.crear_mascota(otro, 'Ajena')
        self.client.force_login(dueno.user)
        respuesta = self.client.get(reverse('mis_mascotas'))
        self.assertContains(respuesta, 'Rex')
        self.assertNotContains(respuesta, 'Ajena')

    def test_sin_mascotas_invita_a_registrar(self):
        self.client.force_login(self.crear_dueno().user)
        self.assertContains(self.client.get(reverse('mis_mascotas')), 'Aún no tienes mascotas')

    def test_ver_ficha_muestra_solo_el_historial_guardado_de_esa_mascota(self):
        dueno = self.crear_dueno()
        rex = self.crear_mascota(dueno, 'Rex')
        otra = self.crear_mascota(dueno, 'Luna')
        Ficha.objects.create(mascota=rex, n_ficha=42)
        profesional = self.crear_profesional()
        self.crear_cita(profesional, rex, con_entrada=True)
        cita_otra = self.crear_cita(profesional, otra, hora='11:00', n_cita=2, con_entrada=True)
        cita_otra.entrada.descripcion = 'Atención de otra mascota'
        cita_otra.entrada.save()
        pendiente = self.crear_cita(profesional, rex, hora='12:00', n_cita=3)
        otitis = Enfermedad.objects.create(descripcion='Otitis externa')
        rex.enfermedades.add(otitis)
        Diagnostico.objects.create(mascota=rex, cita_pendiente=pendiente,
                                   enfermedad=Enfermedad.objects.create(descripcion='Diagnóstico pendiente'))

        self.client.force_login(dueno.user)
        listado = self.client.get(reverse('mis_mascotas'))
        self.assertContains(listado, 'Ver ficha de Rex')
        self.assertNotContains(listado, 'Ver ficha de Luna')
        ficha = self.client.get(reverse('ficha_mascota_cliente', args=[rex.pk]))
        for texto in ('Ficha clínica de Rex', 'Ficha N° 42', 'Control', 'Otitis externa'):
            self.assertContains(ficha, texto)
        for texto in ('Atención de otra mascota', 'Diagnóstico pendiente', 'Retirar Otitis externa'):
            self.assertNotContains(ficha, texto)

    def test_ficha_solo_disponible_para_el_dueno_y_cuando_existe(self):
        dueno, otro = self.crear_dueno(), self.crear_dueno('cli2', '111111111')
        propia = self.crear_mascota(dueno)
        ajena = self.crear_mascota(otro)
        Ficha.objects.create(mascota=ajena, n_ficha=42)
        url_ajena = reverse('ficha_mascota_cliente', args=[ajena.pk])
        self.assertEqual(self.client.get(url_ajena).status_code, 302)
        self.client.force_login(dueno.user)
        self.assertEqual(self.client.get(url_ajena).status_code, 404)
        url_propia = reverse('ficha_mascota_cliente', args=[propia.pk])
        self.assertEqual(self.client.get(url_propia).status_code, 404)
        Ficha.objects.create(mascota=propia, n_ficha=43)
        self.assertEqual(self.client.post(url_propia).status_code, 405)

    def test_veterinario_es_enviado_a_su_intranet(self):
        self.client.force_login(self.crear_profesional().user)
        respuesta = self.client.get(reverse('mis_mascotas'))
        self.assertRedirects(respuesta, reverse('dashboard_veterinario'), fetch_redirect_response=False)

    def test_agendar_desde_una_mascota_la_deja_fija(self):
        dueno = self.crear_dueno()
        mascota = self.crear_mascota(dueno, 'Rex')
        self.client.force_login(dueno.user)
        respuesta = self.client.get(reverse('pagina_agendar'), {'mascota': mascota.id_mascota})
        self.assertContains(respuesta, f'<input type="hidden" name="mascota" value="{mascota.id_mascota}">')
        self.assertContains(respuesta, 'disabled')

    def test_agendar_ignora_mascota_ajena(self):
        dueno, otro = self.crear_dueno(), self.crear_dueno('cli2', '111111111')
        ajena = self.crear_mascota(otro, 'Ajena')
        self.client.force_login(dueno.user)
        respuesta = self.client.get(reverse('pagina_agendar'), {'mascota': ajena.id_mascota})
        self.assertNotContains(respuesta, 'Ajena')
        self.assertNotContains(respuesta, 'type="hidden" name="mascota"')
