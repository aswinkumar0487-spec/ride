from rest_framework import serializers
from .models import Vehicle
from django.contrib.auth import get_user_model

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "email")


class VehicleSerializer(serializers.ModelSerializer):
    owner = UserSerializer(read_only=True)

    class Meta:
        model = Vehicle
        fields = ("id", "owner", "make", "model", "year", "plate_number")
