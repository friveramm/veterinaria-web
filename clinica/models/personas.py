"""Personas con acceso al sistema: profesionales y dueños."""
import uuid

from django.contrib.auth.models import User
from django.db import models

from .campos import FonoField, RutField
from .catalogos import Cargo, Servicio, Sucursal


class Profesional(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil_profesional")
    id_profesional = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rut = RutField(unique=True)
    nombre = models.CharField(max_length=100)
    cargo = models.ForeignKey(Cargo, on_delete=models.PROTECT, related_name="profesionales")
    sucursal = models.ForeignKey(Sucursal, on_delete=models.PROTECT, related_name="profesionales")
    servicios = models.ManyToManyField(Servicio, related_name="profesionales", blank=True, help_text="Servicios/Especialidades que el profesional puede realizar")

    def __str__(self):
        return self.nombre

class Dueno(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="perfil_dueno")
    id_dueno = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rut = RutField(unique=True)
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=100)
    correo = models.EmailField(max_length=50, unique=True)
    fono = FonoField()

    def __str__(self):
        return self.nombre
