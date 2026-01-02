from django.db import models


class ServiceAppointment(models.Model):
    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    SERVICE_TYPES = [
        ('maintenance', 'Routine Maintenance'),
        ('repair', 'Repair'),
        ('oil_change', 'Oil Change'),
        ('tire_service', 'Tire Service'),
        ('brake_service', 'Brake Service'),
        ('other', 'Other'),
    ]

    vehicle = models.ForeignKey('vehicles.Vehicle', on_delete=models.CASCADE, related_name="appointments")
    provider = models.ForeignKey('auth.User', on_delete=models.SET_NULL, null=True, blank=True, related_name="provided_services")
    service_type = models.CharField(max_length=50, choices=SERVICE_TYPES, default='maintenance')
    scheduled_date = models.DateTimeField()
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    progress = models.IntegerField(default=0)  # 0 to 100
    estimated_return_time = models.DateTimeField(null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)
    completed = models.BooleanField(default=False)
    rating = models.IntegerField(default=0, blank=True)
    feedback = models.TextField(blank=True)

    def __str__(self):
        return f"{self.get_service_type_display()} for {self.vehicle} at {self.scheduled_date}"
