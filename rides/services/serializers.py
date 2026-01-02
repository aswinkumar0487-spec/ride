from rest_framework import serializers
from .models import ServiceAppointment
from vehicles.serializers import VehicleSerializer


class ServiceAppointmentSerializer(serializers.ModelSerializer):
    vehicle = VehicleSerializer(read_only=True)

    class Meta:
        model = ServiceAppointment
        fields = ("id", "vehicle", "scheduled_date", "description", "completed")
