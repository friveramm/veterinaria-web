"""Vistas de la app, agrupadas por área.

Se reexportan aquí para que `clinica.urls` y `handler404` sigan usando `views.<nombre>`.
"""
from .api import (
    api_buscar_dueno_por_rut, api_validar_datos_cliente, api_validar_datos_profesional, api_validar_mascota,
    obtener_profesionales_por_servicio, obtener_servicios_por_sucursal,
)
from .clientes import (
    agregar_mascota_cliente, cancelar_cita_cliente, ficha_mascota_cliente, historial_cliente,
    mis_mascotas, pagina_agendar, proximas_citas,
)
from .disponibilidad import api_horas_disponibles
from .jefatura import administrar_profesional, dashboard_jefatura, gestion_profesionales
from .publico import error_404_view, index, redireccionar_por_rol, registro_cliente
from .historial import historial_clinico
from .turnos import guardar_turnos_profesional
from .veterinario import (
    agregar_mascota_veterinario, atender_cita, buscador_pacientes, dashboard_veterinario,
)

__all__ = [
    'agregar_mascota_cliente', 'agregar_mascota_veterinario', 'administrar_profesional',
    'api_buscar_dueno_por_rut', 'api_validar_datos_cliente', 'api_validar_datos_profesional',
    'api_validar_mascota',
    'atender_cita', 'buscador_pacientes', 'dashboard_jefatura', 'dashboard_veterinario',
    'error_404_view', 'ficha_mascota_cliente', 'gestion_profesionales', 'guardar_turnos_profesional',
    'historial_clinico', 'historial_cliente', 'index',
    'obtener_profesionales_por_servicio', 'obtener_servicios_por_sucursal', 'pagina_agendar',
    'proximas_citas', 'redireccionar_por_rol', 'registro_cliente',
]
