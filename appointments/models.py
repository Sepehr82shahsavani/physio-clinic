from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class PhysiotherapistProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="physiotherapist_profile",)
    specialty = models.CharField(max_length=150)
    license_number = models.CharField(max_length=100, unique=True)
    bio = models.TextField(blank=True)
    consultation_fee = models.DecimalField(max_digits=10,decimal_places=2,null=True,blank=True,)
    is_available = models.BooleanField(default=True)

    def clean(self):
        if self.user.role != "physiotherapist":
            raise ValidationError("The selected user must have the physiotherapist role.")

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class PatientProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name="patient_profile",)
    phone_number = models.CharField(max_length=20)
    date_of_birth = models.DateField(null=True, blank=True)
    medical_notes = models.TextField(blank=True)

    def clean(self):
        if self.user.role != "patient":
            raise ValidationError("The selected user must have the patient role.")

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        REJECTED = "rejected", "Rejected"

    patient = models.ForeignKey(PatientProfile,on_delete=models.PROTECT,related_name="appointments",)
    physiotherapist = models.ForeignKey(PhysiotherapistProfile,on_delete=models.PROTECT,related_name="appointments",)
    appointment_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    reason = models.TextField(blank=True)
    status = models.CharField( max_length=20,choices=Status.choices,default=Status.PENDING,)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["appointment_date", "start_time"]
        constraints = [
            models.UniqueConstraint(
                fields=[
                    "physiotherapist",
                    "appointment_date",
                    "start_time",
                ],
                name="unique_physiotherapist_appointment_time",
            ),
        ]

    def clean(self):
        if self.end_time <= self.start_time:
            raise ValidationError(
                "End time must be later than start time."
            )

    def __str__(self):
        return (
            f"{self.patient} - {self.physiotherapist} - "
            f"{self.appointment_date} {self.start_time}"
        )
