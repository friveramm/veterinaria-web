"""Hace cumplir las capas: presentación -> servicios -> repositorios -> modelos.

Sentido de las dependencias permitidas (una capa solo importa de las de su derecha):
views -> services -> repositories -> models; utils no depende de ninguna capa.
"""
import ast
from pathlib import Path

from django.test import SimpleTestCase

RAIZ = Path(__file__).resolve().parent.parent

# capa -> segmentos de módulo que NO puede importar
PROHIBIDO = {
    'views': {'models'},
    'services': {'views'},
    'repositories': {'views', 'services'},
    'models': {'views', 'services', 'repositories'},
    'utils': {'views', 'services', 'repositories', 'models'},
}


def importaciones_internas(archivo):
    """Segmentos de los imports relativos o de `clinica` de un archivo."""
    resultado = []
    for nodo in ast.walk(ast.parse(archivo.read_text())):
        if isinstance(nodo, ast.ImportFrom) and (nodo.level > 0 or (nodo.module or '').startswith('clinica')):
            segmentos = (nodo.module or '').split('.') + [alias.name for alias in nodo.names]
            resultado.append((nodo.lineno, segmentos))
        elif isinstance(nodo, ast.Import):
            for alias in nodo.names:
                if alias.name.startswith('clinica'):
                    resultado.append((nodo.lineno, alias.name.split('.')))
    return resultado


class ArquitecturaEnCapasTest(SimpleTestCase):
    def test_dependencias_entre_capas(self):
        violaciones = []
        for capa, prohibidos in PROHIBIDO.items():
            for archivo in sorted((RAIZ / capa).rglob('*.py')):
                if archivo.name == '__init__.py' and capa in ('models', 'views'):
                    continue  # los __init__ solo reexportan
                for linea, segmentos in importaciones_internas(archivo):
                    if prohibidos & set(segmentos):
                        violaciones.append(f"{archivo.relative_to(RAIZ)}:{linea} importa {'.'.join(segmentos)}")
        self.assertEqual(violaciones, [])

    def test_las_vistas_no_consultan_el_orm(self):
        violaciones = []
        for archivo in sorted((RAIZ / 'views').rglob('*.py')):
            for nodo in ast.walk(ast.parse(archivo.read_text())):
                if isinstance(nodo, ast.Attribute) and nodo.attr == 'objects':
                    violaciones.append(f"{archivo.relative_to(RAIZ)}:{nodo.lineno} usa .objects")
                if isinstance(nodo, ast.Name) and nodo.id == 'get_object_or_404':
                    violaciones.append(f"{archivo.relative_to(RAIZ)}:{nodo.lineno} usa get_object_or_404")
        self.assertEqual(violaciones, [])
