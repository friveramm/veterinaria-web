"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.contrib.auth.views import LoginView, PasswordResetView
from django.urls import include, path, re_path

from clinica.decorators import limitar_peticiones
from clinica.forms import CorreoRestablecimientoForm
from clinica.views import error_404_view

urlpatterns = [
    path('admin/', admin.site.urls),
    # Login con límite de intentos por IP (fuerza bruta); el resto de rutas de auth son las de Django.
    path('accounts/login/', limitar_peticiones('login', maximo=10, ventana=300, metodos=('POST',))(LoginView.as_view()), name='login'),
    path('accounts/password_reset/', limitar_peticiones('restablecer_contrasena', maximo=10, ventana=600, metodos=('POST',))(
        PasswordResetView.as_view(form_class=CorreoRestablecimientoForm, template_name='clinica/restablecer_contrasena.html')),
        name='password_reset'),
    path('accounts/', include('django.contrib.auth.urls')), 
    path('', include('clinica.urls')),
    # Ruta final: las URL inexistentes muestran la página 404 propia también con DEBUG=True. Solo atrapa
    # rutas terminadas en '/', para que APPEND_SLASH siga redirigiendo '/agendar' a '/agendar/'.
    re_path(r'^.*/$', error_404_view),
]

# Manejador personalizado para errores 404, apuntando a la vista definida en clinica/views/
handler404 = 'clinica.views.error_404_view'
