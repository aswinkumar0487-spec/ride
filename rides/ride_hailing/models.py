from django.db import models
from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

User = get_user_model()

class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    USER_TYPE_CHOICES = [
        ('RIDER', 'Rider'),
        ('DRIVER', 'Driver (Service Provider)'),
        ('SERVICE_CENTRE', 'Service Centre (Service Provider)'),
    ]
    user_type = models.CharField(max_length=20, choices=USER_TYPE_CHOICES, default='RIDER')
    phone_number = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    bio = models.TextField(max_length=500, blank=True)
    
    def __str__(self):
        return f"Profile for {self.user.username}"

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()
    else:
        Profile.objects.create(user=instance)

class Ride(models.Model):
    STATUS_CHOICES = [
        ('REQUESTED', 'Requested'),
        ('ACCEPTED', 'Accepted'),
        ('STARTED', 'Started'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    VEHICLE_CHOICES = [
        ('BIKE', 'Bike'),
        ('CAR', 'Car'),
    ]

    rider = models.ForeignKey(User, on_delete=models.CASCADE, related_name="rides")
    driver = models.ForeignKey('drivers.Driver', on_delete=models.SET_NULL, null=True, blank=True, related_name="rides")
    origin = models.CharField(max_length=255)
    destination = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='REQUESTED')
    vehicle_type = models.CharField(max_length=10, choices=VEHICLE_CHOICES, default='CAR')
    distance = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    fare = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    rating = models.IntegerField(default=0, blank=True)
    feedback = models.TextField(blank=True)

    def __str__(self):
        return f"Ride {self.id} from {self.origin} to {self.destination}"
