from rest_framework import serializers
from .models import Ride
from drivers.serializers import DriverSerializer
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email")


class RideSerializer(serializers.ModelSerializer):
    rider = UserSerializer(read_only=True)
    driver = DriverSerializer(read_only=True)

    class Meta:
        model = Ride
        fields = (
            "id",
            "rider",
            "driver",
            "origin",
            "destination",
            "status",
            "vehicle_type",
            "distance",
            "requested_at",
            "started_at",
            "finished_at",
            "fare",
        )
