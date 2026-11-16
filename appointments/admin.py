from django.contrib import admin

from .models import Appointment, PatientProfile, PhysiotherapistProfile, BlockedTime


@admin.register(PatientProfile)
class PatientProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone_number", "date_of_birth")
    search_fields = ("user__username", "user__email", "phone_number")


@admin.register(PhysiotherapistProfile)
class PhysiotherapistProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "specialty",
        "license_number",
        "is_available",
    )
    search_fields = (
        "user__username",
        "user__email",
        "license_number",
        "specialty",
    )
    list_filter = ("is_available", "specialty")


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "physiotherapist",
        "appointment_date",
        "start_time",
        "end_time",
        "status",
    )
    list_filter = ("status", "appointment_date")
    search_fields = (
        "patient__user__username",
        "physiotherapist__user__username",)


from django.contrib import admin
from .models import WorkingHours


@admin.register(WorkingHours)
class WorkingHoursAdmin(admin.ModelAdmin):
    list_display = ("physiotherapist", "weekday", "start_time", "end_time", "is_active")
    list_filter = ("weekday", "is_active", "physiotherapist")
    ordering = ("physiotherapist", "weekday", "start_time")

@admin.register(BlockedTime)
class BlockedTimeAdmin(admin.ModelAdmin):
    list_display = ("physiotherapist", "date", "start_time", "end_time", "reason")
    list_filter = ("date", "physiotherapist")
    ordering = ("date", "start_time")