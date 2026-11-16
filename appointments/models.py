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


class WorkingHours(models.Model):
    class Weekday(models.IntegerChoices):
        SATURDAY = 1, "شنبه"
        SUNDAY = 2, "یکشنبه"
        MONDAY = 3, "دوشنبه"
        TUESDAY = 4, "سه‌شنبه"
        WEDNESDAY = 5, "چهارشنبه"
        THURSDAY = 6, "پنجشنبه"
        FRIDAY = 7, "جمعه"

    physiotherapist = models.ForeignKey(PhysiotherapistProfile, on_delete=models.CASCADE, related_name="working_hours", verbose_name="فیزیوتراپیست")
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices, verbose_name="روز هفته")
    start_time = models.TimeField(verbose_name="ساعت شروع")
    end_time = models.TimeField(verbose_name="ساعت پایان")
    is_active = models.BooleanField(default=True, verbose_name="فعال")

    class Meta:
        verbose_name = "بازه کاری"
        verbose_name_plural = "بازه‌های کاری"
        ordering = ["physiotherapist", "weekday", "start_time"]
        constraints = [
            models.CheckConstraint(condition=models.Q(end_time__gt=models.F("start_time")), name="working_hours_end_after_start"),
            models.CheckConstraint(condition=models.Q(weekday__gte=1, weekday__lte=7), name="working_hours_valid_weekday"),
        ]

    def clean(self):
        super().clean()
        if self.start_time is not None and self.end_time is not None and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "ساعت پایان باید بعد از ساعت شروع باشد."})

        if not self.is_active or not self.physiotherapist_id or self.weekday is None or self.start_time is None or self.end_time is None:
            return

        overlapping = WorkingHours.objects.filter(
            physiotherapist_id=self.physiotherapist_id,
            weekday=self.weekday,
            is_active=True,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        ).exclude(pk=self.pk)

        if overlapping.exists():
            raise ValidationError("این بازه با یکی از بازه‌های کاری فعال این روز تداخل دارد.")

    def __str__(self):
        return f"{self.physiotherapist} | {self.get_weekday_display()} | {self.start_time:%H:%M} تا {self.end_time:%H:%M}"


class BlockedTime(models.Model):
    physiotherapist = models.ForeignKey(PhysiotherapistProfile, on_delete=models.CASCADE, related_name="blocked_times", verbose_name="فیزیوتراپیست")
    date = models.DateField(verbose_name="تاریخ")
    start_time = models.TimeField(verbose_name="ساعت شروع")
    end_time = models.TimeField(verbose_name="ساعت پایان")
    reason = models.CharField(max_length=255, blank=True, verbose_name="دلیل")

    class Meta:
        verbose_name = "زمان مسدود"
        verbose_name_plural = "زمان‌های مسدود"
        ordering = ["date", "start_time"]
        constraints = [
            models.CheckConstraint(condition=models.Q(end_time__gt=models.F("start_time")), name="blocked_time_end_after_start"),
        ]

    def clean(self):
        super().clean()
        if self.start_time is not None and self.end_time is not None and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "ساعت پایان باید بعد از ساعت شروع باشد."})

    def __str__(self):
        return f"{self.physiotherapist} | {self.date} | {self.start_time:%H:%M} تا {self.end_time:%H:%M}"
