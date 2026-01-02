from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import VehicleViewSet, my_vehicles

router = DefaultRouter()
router.register(r"vehicles", VehicleViewSet)

urlpatterns = [
    path("", include(router.urls)),
    path("my-vehicles/", my_vehicles, name="my_vehicles"),
]
