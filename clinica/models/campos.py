"""Campos personalizados (value objects) del dominio."""
from django.db import models


class RutField(models.CharField):
    # Campo para formato de RUT chileno
    description = "RUT Chileno almacenado sin formato (ej: 12345678K)"

    def __init__(self, *args, **kwargs):
        kwargs['max_length'] = 10
        super().__init__(*args, **kwargs)

    def pre_save(self, model_instance, add):
        value = getattr(model_instance, self.attname)
        if value:
            # Limpieza: eliminar puntos, guiones y espacios, pasar K a mayúscula
            value = str(value).replace(".", "").replace("-", "").strip().upper()
            setattr(model_instance, self.attname, value)
        return value


class FonoField(models.CharField):
    # Campo para formato de teléfono chileno (+569)
    description = "Teléfono con formato internacional (ej: +56912345678)"

    def __init__(self, *args, **kwargs):
        kwargs['max_length'] = 15
        super().__init__(*args, **kwargs)
