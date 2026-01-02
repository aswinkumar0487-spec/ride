from django.contrib import admin
from .models import ServiceAppointment

@admin.register(ServiceAppointment)
class ServiceAppointmentAdmin(admin.ModelAdmin):
    list_display = ("vehicle", "scheduled_date", "completed")
