"""Reglas de accesibilidad y UX comprobadas sobre las páginas ya renderizadas."""
import re
from html.parser import HTMLParser

from django.urls import reverse
from django.utils import formats, timezone

from .base import BaseTest

SIN_ETIQUETA = {'hidden', 'submit', 'button', 'reset', 'image'}


class AnalizadorHtml(HTMLParser):
    """Recoge controles, etiquetas, ids y otros elementos relevantes de una página."""

    def __init__(self):
        super().__init__()
        self.controles, self.labels_for, self.ids, self.duplicados = [], set(), set(), set()
        self.dentro_label = 0
        self.lang = None
        self.enlace_salto = False
        self.main_id = None
        self.placeholders = []
        self.imagenes_sin_alt = 0
        self.h1 = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.lang = a.get('lang')
        if 'id' in a:
            (self.duplicados if a['id'] in self.ids else self.ids).add(a['id'])
        if tag == 'main':
            self.main_id = a.get('id')
        if tag == 'a' and a.get('href') == '#contenido':
            self.enlace_salto = True
        if tag == 'h1':
            self.h1 += 1
        if tag == 'img' and 'alt' not in a:
            self.imagenes_sin_alt += 1
        if tag == 'label':
            self.dentro_label += 1
            if 'for' in a:
                self.labels_for.add(a['for'])
        if tag in ('input', 'select', 'textarea'):
            if a.get('type') in SIN_ETIQUETA:
                return
            etiquetado = bool(self.dentro_label or a.get('aria-label') or a.get('aria-labelledby'))
            self.controles.append((tag, a.get('name'), a.get('id'), etiquetado, a.get('type')))
            if a.get('placeholder'):
                self.placeholders.append(a['placeholder'])

    def handle_endtag(self, tag):
        if tag == 'label' and self.dentro_label:
            self.dentro_label -= 1


def analizar(respuesta):
    analizador = AnalizadorHtml()
    analizador.feed(respuesta.content.decode())
    return analizador


class AccesibilidadTest(BaseTest):
    def setUp(self):
        super().setUp()
        self.prof = self.crear_profesional()
        self.dueno = self.crear_dueno()
        self.mascota = self.crear_mascota(self.dueno)
        self.cita = self.crear_cita(self.prof, self.mascota, dia=timezone.localdate(), n_cita=1)
        self.jefe = self.crear_jefe()

    def paginas(self):
        """(usuario, url) de las pantallas principales de cada rol."""
        return [
            (None, reverse('index')), (None, reverse('registro_cliente')), (None, reverse('login')),
            (self.dueno.user, reverse('pagina_agendar')), (self.dueno.user, reverse('agregar_mascota_cliente')),
            (self.dueno.user, reverse('proximas_citas')), (self.dueno.user, reverse('historial_cliente')),
            (self.prof.user, reverse('dashboard_veterinario')), (self.prof.user, reverse('buscador_pacientes')),
            (self.prof.user, reverse('agregar_mascota_vet')),
            (self.prof.user, reverse('atender_cita', args=[self.cita.id_cita])),
            (self.prof.user, reverse('historial_clinico', args=[self.mascota.id_mascota])),
            (self.jefe, reverse('dashboard_jefatura')), (self.jefe, reverse('crear_profesional')),
            (self.jefe, reverse('administrar_profesional', args=[self.prof.id_profesional])),
        ]

    def recorrer(self):
        for usuario, url in self.paginas():
            self.client.logout()
            if usuario:
                self.client.force_login(usuario)
            respuesta = self.client.get(url)
            self.assertEqual(respuesta.status_code, 200, url)
            yield url, analizar(respuesta), respuesta

    def test_todo_control_tiene_etiqueta(self):
        sin_etiqueta = []
        for url, pagina, _ in self.recorrer():
            for tag, nombre, ident, etiquetado, tipo in pagina.controles:
                if not (etiquetado or (ident and ident in pagina.labels_for)):
                    sin_etiqueta.append(f"{url}: <{tag} name={nombre} id={ident}>")
        self.assertEqual(sin_etiqueta, [])

    def test_etiquetas_apuntan_a_controles_existentes_y_ids_unicos(self):
        for url, pagina, _ in self.recorrer():
            with self.subTest(url=url):
                self.assertEqual(pagina.labels_for - pagina.ids, set(), 'label for= sin control')
                self.assertEqual(pagina.duplicados, set(), 'ids duplicados')

    def test_estructura_basica_de_cada_pagina(self):
        for url, pagina, _ in self.recorrer():
            with self.subTest(url=url):
                self.assertEqual(pagina.lang, 'es')
                self.assertTrue(pagina.enlace_salto, 'falta el enlace "Saltar al contenido"')
                self.assertEqual(pagina.main_id, 'contenido')
                self.assertEqual(pagina.imagenes_sin_alt, 0)

    def test_placeholders_usan_elipsis_tipografica(self):
        for url, pagina, _ in self.recorrer():
            for texto in pagina.placeholders:
                self.assertNotIn('...', texto, f'{url}: {texto}')


class MensajesYCopyTest(BaseTest):
    def test_mensajes_se_ven_en_todas_las_pantallas_del_veterinario(self):
        """Antes el buscador no mostraba los mensajes de éxito tras registrar un paciente."""
        prof = self.crear_profesional()
        self.crear_dueno(rut='123456785')
        self.client.force_login(prof.user)
        respuesta = self.client.post(reverse('agregar_mascota_vet'), {
            'rut_dueno': '12.345.678-5', 'nombre': 'Luna', 'especie': 'Gato', 'fec_nac': '2022-02-02'}, follow=True)
        self.assertContains(respuesta, 'agregado con éxito')
        self.assertContains(respuesta, 'role="status"')

    def test_advertencias_y_errores_tienen_rol_alert_y_clase_correcta(self):
        self.client.force_login(self.crear_jefe())
        self.client.post(reverse('dashboard_jefatura'), {'action': 'crear_cargo', 'descripcion': 'Jefatura'})
        respuesta = self.client.post(reverse('dashboard_jefatura'),
                                     {'action': 'crear_cargo', 'descripcion': 'jefatura'}, follow=True)
        self.assertContains(respuesta, 'alert alert-warning')
        self.assertContains(respuesta, 'role="alert"')

    def test_el_mes_del_dashboard_esta_en_espanol(self):
        self.client.force_login(self.crear_jefe())
        respuesta = self.client.get(reverse('dashboard_jefatura'))
        mes = respuesta.context['mes_nombre']
        self.assertEqual(mes, formats.date_format(timezone.localdate(), 'F Y'))
        for ingles in ('January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
                       'September', 'October', 'November', 'December'):
            self.assertNotIn(ingles, mes)

    def test_pluralizacion_de_citas(self):
        prof = self.crear_profesional()
        self.crear_cita(prof, self.crear_mascota(self.crear_dueno()), n_cita=1)
        self.client.force_login(self.crear_jefe())
        contenido = self.client.get(reverse('dashboard_jefatura')).content.decode()
        self.assertRegex(contenido, r'1 cita(?!s)')
        self.assertNotRegex(contenido, r'\b1 citas\b')

    def test_404_con_texto_actualizado(self):
        respuesta = self.client.get('/prueba/')
        self.assertContains(respuesta, 'de la competencia', status_code=404)
        self.assertNotContains(respuesta, 'enemiga', status_code=404)

    def test_index_js_solo_se_carga_en_la_portada(self):
        self.client.force_login(self.crear_dueno().user)
        proximas = self.client.get(reverse('proximas_citas')).content.decode()
        self.assertNotIn('js/index.js', proximas)
        self.assertIn('js/index.js', self.client.get(reverse('index')).content.decode())


class EsteticaTest(BaseTest):
    def test_la_interfaz_no_usa_emojis(self):
        """Estética minimalista y delicada: sin emojis en plantillas, scripts ni estilos."""
        from pathlib import Path
        emoji = re.compile('[\U0001F000-\U0001FAFF☀-☄☆-➿️⬀-⯿]')
        raiz = Path(__file__).resolve().parent.parent
        encontrados = []
        for patron in ('templates/**/*.html', 'static/**/*.js', 'static/**/*.css'):
            for archivo in sorted(raiz.glob(patron)):
                for numero, linea in enumerate(archivo.read_text().splitlines(), 1):
                    if emoji.search(linea):
                        encontrados.append(f"{archivo.relative_to(raiz)}:{numero}")
        self.assertEqual(encontrados, [])


class SinDialogosNativosTest(BaseTest):
    """Las confirmaciones usan el modal propio: nada de confirm(), alert() ni prompt() del navegador."""

    def test_plantillas_y_scripts_no_usan_dialogos_del_navegador(self):
        from pathlib import Path
        raiz = Path(__file__).resolve().parent.parent
        patron = re.compile(r'\b(?:window\.)?(?:confirm|alert|prompt)\s*\(')
        usos = [str(a.relative_to(raiz)) for carpeta in ('templates', 'static/clinica/js')
                for a in (raiz / carpeta).rglob('*') if a.suffix in ('.html', '.js') and patron.search(a.read_text())]
        self.assertEqual(usos, [])

    def test_las_bases_incluyen_el_modal_de_confirmacion(self):
        dueno = self.crear_dueno()
        self.client.force_login(dueno.user)
        self.assertContains(self.client.get(reverse('proximas_citas')), 'id="modal-confirmar"')
