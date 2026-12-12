"""Utilidades para armar nombres de personas a partir de los campos del formulario."""


def construir_nombres(primer_nombre, segundo_nombre, primer_apellido, segundo_apellido):
    """Devuelve (first_name, last_name, nombre_completo) sin espacios sobrantes."""
    first_name = f"{primer_nombre.strip()} {segundo_nombre.strip()}".strip()
    last_name = f"{primer_apellido.strip()} {segundo_apellido.strip()}".strip()
    return first_name, last_name, f"{first_name} {last_name}".strip()


def construir_nombres_desde_post(post):
    """Lee los cuatro campos de nombre de un QueryDict y devuelve construir_nombres()."""
    return construir_nombres(
        post.get('primer_nombre', ''), post.get('segundo_nombre', ''),
        post.get('primer_apellido', ''), post.get('segundo_apellido', ''))
