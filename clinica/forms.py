"""Formularios de autenticación con la validación de correo del portal."""
from django.contrib.auth.forms import PasswordResetForm
from django.forms import EmailField

from .services.entradas import validar_correo


class CorreoRestablecimientoForm(PasswordResetForm):
    email = EmailField(max_length=254, error_messages={'invalid': 'Ingresa un correo electrónico válido.'})

    def clean_email(self):
        return validar_correo(self.cleaned_data['email'])
