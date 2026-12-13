"""Excepciones y utilidades de errores compartidas por la capa de servicios."""


class ErrorDeNegocio(Exception):
    """Regla de negocio incumplida. El mensaje está pensado para mostrarse al usuario."""


class CitaYaCalificada(ErrorDeNegocio):
    """La cita ya tiene una evaluación y las reseñas no son editables."""


class PatologiaFueraDelCatalogo(ErrorDeNegocio):
    """El nombre es válido y queda disponible para proponer un alta."""

    def __init__(self, nombre):
        self.nombre = nombre
        super().__init__("La patología no existe en el catálogo.")


def mensaje_de_validacion(error):
    """Convierte un ValidationError de Django en un texto único para el usuario."""
    if hasattr(error, 'message_dict'):
        return " ".join(mensajes[0] for mensajes in error.message_dict.values())
    if hasattr(error, 'messages'):
        return " ".join(error.messages)
    return str(error)
