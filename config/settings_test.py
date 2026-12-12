"""Configuración para ejecutar las pruebas sin PostgreSQL ni credenciales."""
from .settings import *  # noqa: F401,F403

SECRET_KEY = 'clave-solo-para-pruebas'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

# Hash rápido para acelerar la creación de usuarios en las pruebas.
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
