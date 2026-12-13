"""Consultas sobre catálogos: sucursales, servicios y cargos."""
from ..models import Cargo, ConfiguracionClinica, HorarioLaboral, Servicio, Sucursal

DIAS_SEMANA = HorarioLaboral.DIAS_SEMANA


def listar_sucursales():
    return Sucursal.objects.all()


def listar_servicios():
    return Servicio.objects.all()


def listar_servicios_por_nombre():
    return Servicio.objects.order_by('descripcion')


def listar_servicios_por_monto_descendente():
    return Servicio.objects.order_by('-monto', 'descripcion', 'n_servicio')


def listar_cargos():
    return Cargo.objects.all()


def obtener_sucursal(sucursal_id):
    """Devuelve la sucursal o lanza Sucursal.DoesNotExist."""
    return Sucursal.objects.get(id_sucursal=sucursal_id)


def servicios_de_sucursal(sucursal):
    return sucursal.servicios.all()


def obtener_configuracion():
    """Devuelve la configuración de la clínica o None si aún no se ha cargado."""
    return ConfiguracionClinica.objects.first()
