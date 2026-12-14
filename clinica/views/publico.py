"""Páginas públicas: inicio, registro de clientes, router por rol y error 404."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.shortcuts import redirect, render

from ..decorators import limitar_peticiones
from ..repositories import catalogos, citas
from ..services.errores import ErrorDeNegocio, mensaje_de_validacion
from ..services.registro import registrar_cliente


SERVICIOS_POR_PAGINA = 6
RESENAS_EN_PORTADA = 4


def index(request):
    """Inicio público: servicios (6 por página), mejores reseñas y promedio general."""
    if request.user.is_superuser:
        return redirect('dashboard_jefatura')

    context = {
        'servicios': Paginator(catalogos.listar_servicios_por_nombre(), SERVICIOS_POR_PAGINA).get_page(
            request.GET.get('servicios')),
        'feedbacks': citas.mejores_evaluaciones(RESENAS_EN_PORTADA),
        'configuracion': catalogos.obtener_configuracion(),
        'promedio_general': citas.promedio_evaluaciones(),
    }
    return render(request, 'clinica/index.html', context)


@login_required
def redireccionar_por_rol(request):
    """Router posterior al login: lleva a cada usuario a su panel según su rol."""
    if request.user.is_superuser:
        return redirect('dashboard_jefatura')
    if hasattr(request.user, 'perfil_profesional'):
        return redirect('dashboard_veterinario')
    if hasattr(request.user, 'perfil_dueno'):
        return redirect('historial_cliente')
    return redirect('index')


@limitar_peticiones('registro', maximo=10, ventana=3600, metodos=('POST',))
def registro_cliente(request):
    """Registro público de clientes: crea el usuario de acceso y su ficha de dueño."""
    if request.user.is_authenticated:
        return redirect('redireccionar_por_rol')

    if request.method == 'POST':
        post = request.POST
        primer_nombre = post.get('primer_nombre', '').strip()
        try:
            registrar_cliente(
                rut=post.get('rut'),
                username=post.get('username', '').strip(),
                email=post.get('email', '').strip(),
                password=post.get('password'),
                direccion=post.get('direccion', '').strip(),
                fono=post.get('fono', '').strip(),
                primer_nombre=primer_nombre,
                segundo_nombre=post.get('segundo_nombre', ''),
                primer_apellido=post.get('primer_apellido', ''),
                segundo_apellido=post.get('segundo_apellido', ''),
            )
        except ErrorDeNegocio as e:
            messages.error(request, str(e))
            return redirect('registro_cliente')
        except ValidationError as e:
            messages.error(request, mensaje_de_validacion(e))
            return redirect('registro_cliente')
        except (IntegrityError, ValueError):
            messages.error(request, "No se pudo crear la cuenta. Revisa los datos ingresados e intenta nuevamente.")
            return redirect('registro_cliente')

        request.session['registro_cliente_confirmado'] = primer_nombre
        return redirect('registro_cliente')

    nombre_usuario = request.session.pop('registro_cliente_confirmado', None)
    return render(request, 'clinica/registro.html', {
        'registro_exitoso': nombre_usuario is not None,
        'nombre_usuario': nombre_usuario,
    })


def error_404_view(request, exception=None):
    """Manejador del error 404: renderiza la plantilla personalizada."""
    return render(request, 'clinica/404.html', status=404)
