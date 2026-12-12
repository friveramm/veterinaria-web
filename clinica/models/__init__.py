"""Modelos de la app, agrupados por dominio y reexportados para mantener `clinica.models.X`."""
from .campos import FonoField, RutField
from .catalogos import Cargo, ConfiguracionClinica, Enfermedad, Servicio, Sucursal
from .citas import Cita, DetalleCita, EntradaCita, Feedback, HorarioLaboral
from .mascotas import Ficha, Mascota
from .personas import Dueno, Profesional

__all__ = [
    'Cargo', 'Cita', 'ConfiguracionClinica', 'DetalleCita', 'Dueno', 'Enfermedad', 'EntradaCita', 'Feedback', 'Ficha',
    'FonoField', 'HorarioLaboral', 'Mascota', 'Profesional', 'RutField', 'Servicio', 'Sucursal',
]
