from datetime import datetime, timedelta
from django.utils import timezone
from .models import Appointment, BlockedTime, WorkingHours

#----------------------------------------------------------
SESSION_MINUTES = 60
REST_MINUTES = 15
SLOT_STEP = timedelta(minutes=SESSION_MINUTES + REST_MINUTES)
SESSION_LENGTH = timedelta(minutes=SESSION_MINUTES)


def get_weekday_number(selected_date):
    """تبدیل روز پایتون به قرارداد شنبه=۱ تا جمعه=۷."""
    return ((selected_date.weekday() + 2) % 7) + 1


def get_available_slots(physiotherapist, selected_date):
    now = timezone.localtime()

    if selected_date < now.date() or not physiotherapist.is_available:
        return []

    working_hours = WorkingHours.objects.filter(
        physiotherapist=physiotherapist,
        weekday=get_weekday_number(selected_date),
        is_active=True,
    ).order_by("start_time")

    blocked_times = list(BlockedTime.objects.filter(
        physiotherapist=physiotherapist,
        date=selected_date,
    ))

    appointments = list(Appointment.objects.filter(
        physiotherapist=physiotherapist,
        appointment_date=selected_date,
    ).exclude(
        status__in=[
            Appointment.Status.CANCELLED,
            Appointment.Status.REJECTED,
        ]
    ))

    slots = []
    local_now = now.replace(tzinfo=None)

    for hours in working_hours:
        slot_start = datetime.combine(selected_date, hours.start_time)
        work_end = datetime.combine(selected_date, hours.end_time)

        while slot_start + SESSION_LENGTH <= work_end:
            slot_end = slot_start + SESSION_LENGTH

            blocked = any(
                slot_start < datetime.combine(item.date, item.end_time)
                and slot_end > datetime.combine(item.date, item.start_time)
                for item in blocked_times
            )

            occupied = any(
                slot_start < datetime.combine(item.appointment_date, item.end_time) + timedelta(minutes=REST_MINUTES)
                and slot_end + timedelta(minutes=REST_MINUTES)
                > datetime.combine(item.appointment_date, item.start_time)
                for item in appointments
            )

            if slot_start > local_now and not blocked and not occupied:
                slots.append({
                    "start_time": slot_start.strftime("%H:%M"),
                    "end_time": slot_end.strftime("%H:%M"),
                })

            slot_start += SLOT_STEP

    return slots
