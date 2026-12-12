"""Catálogos: cargos, servicios, sucursales, enfermedades y configuración de la clínica."""
import uuid
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Cargo(models.Model):
    id_cargo = models.AutoField(primary_key=True)
    descripcion = models.CharField(max_length=50)

    def __str__(self):
        return self.descripcion

class Servicio(models.Model):
    id_servicio = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    n_servicio = models.IntegerField(unique=True, help_text="Código correlativo del servicio")
    descripcion = models.CharField(max_length=100)
    monto = models.IntegerField()
    divisa = models.CharField(max_length=3, default="CLP")
    duracion_minutos = models.PositiveIntegerField(default=30, help_text="Duración estimada del procedimiento en minutos")

    def __str__(self):
        return f"{self.descripcion} ({self.monto} {self.divisa})"

class Sucursal(models.Model):
    id_sucursal = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    n_sucursal = models.IntegerField(unique=True)
    descripcion = models.CharField(max_length=50)
    # Una sucursal ofrece distintos servicios
    servicios = models.ManyToManyField(Servicio, related_name="sucursales", blank=True)

    def __str__(self):
        return self.descripcion

class Enfermedad(models.Model):
    id_enfermedad = models.AutoField(primary_key=True)
    descripcion = models.CharField(max_length=100)

    def __str__(self):
        return self.descripcion


class ConfiguracionClinica(models.Model):
    """Datos editables de la clínica que se muestran en la portada. Existe una única fila (pk=1)."""
    puntuacion_google = models.DecimalField(
        max_digits=2, decimal_places=1, validators=[MinValueValidator(0), MaxValueValidator(5)],
        help_text="Puntuación promedio de la clínica en Google Maps, de 0 a 5. Se actualiza a mano.")
    url_resenas_google = models.URLField(max_length=500, help_text="Enlace a las reseñas de la clínica en Google Maps")

    class Meta:
        verbose_name = "configuración de la clínica"
        verbose_name_plural = "configuración de la clínica"

    def save(self, *args, **kwargs):
        self.pk = 1  # fila única: guardar de nuevo reemplaza la existente
        kwargs['force_insert'] = False
        super().save(*args, **kwargs)

    @property
    def estrellas(self):
        """Cinco valores booleanos (estrella llena o vacía) según la puntuación redondeada."""
        llenas = int(Decimal(str(self.puntuacion_google)) + Decimal('0.5'))
        return [numero <= llenas for numero in range(1, 6)]

    def __str__(self):
        return f"Configuración de la clínica (Google {self.puntuacion_google})"
