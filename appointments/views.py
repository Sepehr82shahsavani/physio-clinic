from rest_framework.permissions import AllowAny
from .serializers import PhysiotherapistSerializer
from django.db import IntegrityError, transaction
from django.utils import timezone
from .models import PatientProfile, PhysiotherapistProfile
from rest_framework import generics
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Appointment
from .serializers import AppointmentSerializer




#----------------------------------------------------------------------------------------------


class PhysiotherapistListView(generics.ListAPIView):
    queryset = (PhysiotherapistProfile.objects.filter(is_available=True, user__is_active=True).select_related("user"))
    serializer_class = PhysiotherapistSerializer
    permission_classes = [AllowAny]

class AppointmentCreateView(generics.CreateAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        user = self.request.user
        if user.role != "patient":
            raise PermissionDenied("Only patients can book appointments.")
        patient = PatientProfile.objects.filter(user=user).first()
        if patient is None:
            raise ValidationError({"patient": "Create a patient profile before booking."})
        data = serializer.validated_data
        appointment_date = data["appointment_date"]
        start_time = data["start_time"]
        end_time = data["end_time"]
        now = timezone.localtime()
        if appointment_date < now.date() or (
            appointment_date == now.date() and start_time <= now.time()
        ):
            raise ValidationError({"appointment_date": "Appointment must be in the future."})
        try:
            with transaction.atomic():
                physiotherapist = (
                    PhysiotherapistProfile.objects.select_for_update()
                    .get(pk=data["physiotherapist"].pk)
                )
                if not physiotherapist.is_available or not physiotherapist.user.is_active:
                    raise ValidationError({
                        "physiotherapist": "This physiotherapist is not available."
                    })
                has_overlap = Appointment.objects.filter(
                    physiotherapist=physiotherapist,
                    appointment_date=appointment_date,
                    start_time__lt=end_time,
                    end_time__gt=start_time,
                ).exclude(
                    status__in=[
                        Appointment.Status.CANCELLED,
                        Appointment.Status.REJECTED,
                    ]
                ).exists()
                if has_overlap:
                    raise ValidationError({
                        "start_time": "This time overlaps an existing appointment."
                    })
                serializer.save(patient=patient, physiotherapist=physiotherapist)
        except IntegrityError as exc:
            raise ValidationError({
                "detail": "The appointment could not be saved because of "
                          "a database constraint. Check the selected time."
            }) from exc


class MyAppointmentListView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        if user.role != "patient":
            raise PermissionDenied(
                "Only patients can view their appointments."
            )

        return (
            Appointment.objects
            .filter(patient__user=user)
            .select_related(
                "patient__user",
                "physiotherapist__user",
            )
            .order_by("-appointment_date", "-start_time")
        )



class AppointmentCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if request.user.role != "patient":
            raise PermissionDenied("Only patients can cancel appointments.")

        with transaction.atomic():
            appointment = get_object_or_404(
                Appointment.objects.select_for_update(),
                pk=pk,
                patient__user=request.user,
            )

            if appointment.status in (
                Appointment.Status.COMPLETED,
                Appointment.Status.REJECTED,
            ):
                raise ValidationError({
                    "status": "Completed or rejected appointments cannot be cancelled."
                })

            if appointment.status != Appointment.Status.CANCELLED:
                appointment.status = Appointment.Status.CANCELLED
                appointment.save(
                    update_fields=["status", "updated_at"]
                )

            data = AppointmentSerializer(
                appointment,
                context={"request": request},
            ).data

        return Response(data)




class PhysiotherapistAppointmentListView(generics.ListAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role != "physiotherapist":
            raise PermissionDenied("Only physiotherapists can access this list.")

        return (Appointment.objects.filter(physiotherapist__user=user).select_related("patient__user","physiotherapist__user",).order_by("appointment_date", "start_time"))

class PhysiotherapistAppointmentStatusView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if getattr(request.user, "role", None) != "physiotherapist":
            raise PermissionDenied("Only physiotherapists can update appointment status.")
        new_status = request.data.get("status")
        allowed_statuses = [
            Appointment.Status.CONFIRMED,
            Appointment.Status.REJECTED,
            Appointment.Status.COMPLETED,
        ]
        if new_status not in allowed_statuses:
            raise ValidationError({"status": "Choose confirmed, rejected, or completed."})
        allowed_transitions = {
            Appointment.Status.PENDING: [
                Appointment.Status.CONFIRMED,
                Appointment.Status.REJECTED,
            ],
            Appointment.Status.CONFIRMED: [Appointment.Status.COMPLETED],
        }
        with transaction.atomic():
            appointment = get_object_or_404(
                Appointment.objects.select_for_update(),
                pk=pk,
                physiotherapist__user=request.user,
            )
            next_statuses = allowed_transitions.get(appointment.status, [])
            if new_status not in next_statuses:
                raise ValidationError({
                    "status": (
                        f"Cannot change status from "
                        f"{appointment.status} to {new_status}."
                    )
                })
            appointment.status = new_status
            appointment.save(update_fields=["status", "updated_at"])
            data = AppointmentSerializer(appointment, context={"request": request}).data
        return Response(data)
