from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()


class Driver(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    license_number = models.CharField(max_length=64)

    def __str__(self):
        return "Driver {self.user.username}"
