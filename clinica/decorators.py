"""Decoradores de control de acceso por rol (RBAC) y de límite de peticiones."""
from functools import wraps

from django.contrib import messages
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect


def veterinario_required(view_func):
    """Restringe el acceso a usuarios con perfil profesional (403 en caso contrario)."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and hasattr(request.user, 'perfil_profesional'):
            return view_func(request, *args, **kwargs)
        raise PermissionDenied
    return _wrapped_view


def dueno_required(view_func):
    """Restringe el acceso a usuarios con perfil de dueño y redirige al resto a su intranet."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and hasattr(request.user, 'perfil_dueno'):
            return view_func(request, *args, **kwargs)
        messages.error(request, "Acceso denegado: Se requiere una cuenta de Cliente para agendar.")
        return redirect('dashboard_veterinario')
    return _wrapped_view


def jefe_required(view_func):
    """Restringe el acceso a la jefatura (superusuarios)."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_superuser:
            return view_func(request, *args, **kwargs)
        raise PermissionDenied
    return _wrapped_view


def limitar_peticiones(clave, maximo, ventana, metodos=None, json=False):
    """Limita las peticiones por IP en una ventana fija de `ventana` segundos (responde 429).

    Mitiga fuerza bruta y enumeración de datos. `metodos` restringe el conteo a ciertos métodos
    HTTP (ej: solo POST). El contador usa la caché de Django: con varios procesos se necesita una
    caché compartida (Redis, Memcached) para que el límite sea global. Detrás de un proxy hay que
    configurar la IP real del cliente.
    """
    def decorador(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if metodos is None or request.method in metodos:
                llave = f"limite:{clave}:{request.META.get('REMOTE_ADDR', 'desconocida')}"
                cache.add(llave, 0, timeout=ventana)
                try:
                    intentos = cache.incr(llave)
                except ValueError:  # la clave expiró entre add() e incr()
                    cache.set(llave, 1, timeout=ventana)
                    intentos = 1
                if intentos > maximo:
                    if json:
                        respuesta = JsonResponse({'error': 'Demasiadas solicitudes. Intenta más tarde.'}, status=429)
                    else:
                        respuesta = HttpResponse('Demasiados intentos. Intenta nuevamente en unos minutos.',
                                                 status=429, content_type='text/plain; charset=utf-8')
                    respuesta['Retry-After'] = str(ventana)
                    return respuesta
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorador
