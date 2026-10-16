from rest_framework import serializers

from .models import Appointment, PhysiotherapistProfile


class PhysiotherapistSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = PhysiotherapistProfile
        fields = [
            "id",
            "full_name",
            "specialty",
            "bio",
            "consultation_fee",
            "is_available",
        ]

    def get_full_name(self, obj):
        return obj.user.get_full_name() or obj.user.username


class AppointmentSerializer(serializers.ModelSerializer):
    patient_name = serializers.SerializerMethodField()
    physiotherapist_name = serializers.SerializerMethodField()
    physiotherapist = serializers.PrimaryKeyRelatedField(
        queryset=PhysiotherapistProfile.objects.filter(is_available=True)
    )

    class Meta:
        model = Appointment
        fields = [
            "id",
            "patient_name",
            "physiotherapist",
            "physiotherapist_name",
            "appointment_date",
            "start_time",
            "end_time",
            "reason",
            "status",
            "notes",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "patient_name",
            "physiotherapist_name",
            "status",
            "notes",
            "created_at",
        ]

    def get_patient_name(self, obj):
        return obj.patient.user.get_full_name() or obj.patient.user.username

    def get_physiotherapist_name(self, obj):
        user = obj.physiotherapist.user
        return user.get_full_name() or user.username

    def validate(self, attrs):
        start_time = attrs.get(
            "start_time",
            getattr(self.instance, "start_time", None),
        )
        end_time = attrs.get("end_time",getattr(self.instance, "end_time", None),)

        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError(
                {"end_time": "زمان پایان باید بعد از زمان شروع باشد."}
            )

        return attrs
