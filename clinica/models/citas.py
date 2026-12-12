"""Agenda: horarios laborales, citas, detalle, entradas clínicas y evaluaciones."""
import datetime
import uuid

from django.core.exceptions import ValidationError
from django.db import models

from .catalogos import Servicio, Sucursal
from .mascotas import Mascota
from .personas import Profesional


class HorarioLaboral(models.Model):
    DIAS_SEMANA = [
        (0, "Lunes"),
        (1, "Martes"),
        (2, "Miércoles"),
        (3, "Jueves"),
        (4, "Viernes"),
        (5, "Sábado"),
        (6, "Domingo"),
    ]

    id_horario = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    profesional = models.ForeignKey(Profesional, on_delete=models.CASCADE, related_name="horarios")
    sucursal = models.ForeignKey(Sucursal, on_delete=models.CASCADE, related_name="horarios")
    dia_semana = models.IntegerField(choices=DIAS_SEMANA)
    hora_inicio = models.TimeField()
    hora_fin = models.TimeField()
    activo = models.BooleanField(default=True, help_text="Permite desactivar un día feriado o libre rápidamente")

    class Meta:
        # Evitar que un profesional tenga horarios duplicados el mismo día y en el mismo bloque
        unique_together = ['profesional', 'dia_semana', 'hora_inicio']

    def __str__(self):
        return f"{self.profesional.nombre} - {self.get_dia_semana_display()} ({self.hora_inicio} a {self.hora_fin})"

class Cita(models.Model):
    id_cita = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    n_cita = models.IntegerField(unique=True)
    mascota = models.ForeignKey(Mascota, on_delete=models.CASCADE, related_name="citas")
    profesional = models.ForeignKey(Profesional, on_delete=models.PROTECT, related_name="citas")
    sucursal = models.ForeignKey(Sucursal, on_delete=models.PROTECT, related_name="citas")
    
    # Para simplificar la lógica, se asume que la duración de la cita se hereda del servicio seleccionado en DetalleCita, pero se puede agregar un campo específico si se desea permitir duraciones personalizadas    
    dia = models.DateField()
    hora = models.TimeField(help_text="Hora de inicio de la cita")
    duracion_minutos = models.PositiveIntegerField(default=30, help_text="Se hereda del servicio seleccionado")
    hora_fin = models.TimeField(editable=False, null=True, blank=True, help_text="Calculado automáticamente")
    
    monto_total = models.IntegerField(default=0)
    divisa = models.CharField(max_length=3, default="CLP")

    # Cita puede tener varios servicios asociados a través de DetalleCita
    servicios = models.ManyToManyField(Servicio, through="DetalleCita", related_name="citas")

    def __str__(self):
        return f"Cita {self.n_cita} - {self.dia} {self.hora}"
    
    def clean(self):
        super().clean()
        if not self.dia or not self.hora:
            return

        # 1. Calcular automáticamente la hora_fin antes de validar
        start_datetime = datetime.datetime.combine(self.dia, self.hora)
        end_datetime = start_datetime + datetime.timedelta(minutes=self.duracion_minutos)
        self.hora_fin = end_datetime.time()

        # 2. ¿El profesional trabaja ese día en esa hora?
        dia_semana_num = self.dia.weekday() # 0 = Lunes, 6 = Domingo
        en_horario = HorarioLaboral.objects.filter(
            profesional=self.profesional,
            sucursal=self.sucursal,
            dia_semana=dia_semana_num,
            hora_inicio__lte=self.hora,
            hora_fin__gte=self.hora_fin,
            activo=True
        ).exists()

        if not en_horario:
            raise ValidationError(f"El profesional {self.profesional.nombre} no atiende en esa sucursal en el bloque solicitado ({self.hora} - {self.hora_fin}).")

        # 3. Choque de horarios
        # Dos bloques (A, B) y (C, D) chocan si: A < D y B > C
        choca_cita = Cita.objects.filter(
            profesional=self.profesional,
            dia=self.dia,
            hora__lt=self.hora_fin,
            hora_fin__gt=self.hora
        ).exclude(id_cita=self.id_cita).exists() # Excluirse a sí misma si se está editando

        if choca_cita:
            raise ValidationError(f"Agenda ocupada. El profesional ya tiene una cita agendada en ese rango de tiempo.")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

class DetalleCita(models.Model):
    id_detalle_cita = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cita = models.ForeignKey(Cita, on_delete=models.CASCADE, related_name="detalles")
    servicio = models.ForeignKey(Servicio, on_delete=models.PROTECT, related_name="detalles_cita")
    monto_total = models.IntegerField(help_text="Monto cobrado por este servicio específico en la cita")

    def clean(self):
            # Regla de negocio: Valida que se pueda realizar la cita en base al profesional y disponibilidad de la sucursal para el servicio solicitado
            super().clean()
            
            if self.cita and self.servicio:
                # Validar que el profesional de la cita sepa hacer el servicio
                if not self.cita.profesional.servicios.filter(id_servicio=self.servicio.id_servicio).exists():
                    raise ValidationError({
                        'servicio': f"El profesional {self.cita.profesional.nombre} no cuenta con la especialización/capacitación para realizar el servicio: '{self.servicio.descripcion}'."
                    })
                
                # Validar que la sucursal de la cita cuente con ese servicio disponible
                if not self.cita.sucursal.servicios.filter(id_servicio=self.servicio.id_servicio).exists():
                    raise ValidationError({
                        'servicio': f"La sucursal '{self.cita.sucursal.descripcion}' no ofrece el servicio solicitado en este momento."
                    })

    def save(self, *args, **kwargs):
        # Forzar para ejecutar el método clean() antes de guardar en la BD
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Detalle Cita {self.cita.n_cita} - Servicio: {self.servicio.descripcion}"

class EntradaCita(models.Model):
    # Representa las anotaciones, recetas, etc que genera el profesional en la cita
    id_entrada_cita = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cita = models.OneToOneField(Cita, on_delete=models.CASCADE, related_name="entrada")
    descripcion = models.TextField(help_text="Anotaciones de la consulta o receta médica")

    def __str__(self):
        return f"Entrada Médica Cita {self.cita.n_cita}"

class Feedback(models.Model):
    id_feedback = models.AutoField(primary_key=True)
    cita = models.OneToOneField(Cita, on_delete=models.CASCADE, related_name="feedback")
    descripcion = models.TextField(blank=True, null=True)
    n_estrellas = models.IntegerField()

    def __str__(self):
        return f"Feedback Cita {self.cita.n_cita} - {self.n_estrellas} Estrellas"
