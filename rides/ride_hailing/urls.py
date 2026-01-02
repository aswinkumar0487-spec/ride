from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import RideViewSet

from . import views

router = DefaultRouter()
router.register("rides", views.RideViewSet)

urlpatterns = [
    path("api/", include(router.urls)),
    path("", views.index, name='ride_index'),
    path("history/", views.history, name='ride_history'),
    path("estimate-fare/", views.estimate_fare, name='estimate_fare'),
    path("search-location/", views.search_location, name='search_location'),
    path("simulate-action/<int:ride_id>/", views.simulate_ride_action, name='simulate_ride_action'),
    path("feedback/<int:ride_id>/", views.submit_ride_feedback, name='submit_ride_feedback'),
]
