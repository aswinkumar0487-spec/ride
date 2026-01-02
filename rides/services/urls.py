from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ServiceAppointmentViewSet, service_history

router = DefaultRouter()
router.register(r"appointments", ServiceAppointmentViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("history/", service_history, name="service_history"),
]
