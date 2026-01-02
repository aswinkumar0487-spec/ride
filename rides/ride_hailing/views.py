from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Ride
from rest_framework import viewsets, permissions
from .serializers import RideSerializer
from django.utils import timezone

from django.contrib import messages

import random
from django.http import JsonResponse
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import logging

logger = logging.getLogger(__name__)


def calculate_real_distance(origin_str, dest_str):
    """Calculate distance between two addresses using geopy. Returns (distance, origin_address, dest_address)."""
    try:
        geolocator = Nominatim(user_agent="ride_hailing_premium_app", timeout=10)
        location1 = geolocator.geocode(origin_str)
        location2 = geolocator.geocode(dest_str)
        
        if location1 and location2:
            point1 = (location1.latitude, location1.longitude)
            point2 = (location2.latitude, location2.longitude)
            distance_km = geodesic(point1, point2).kilometers
            return round(distance_km, 2), location1.address, location2.address
    except Exception as e:
        logger.error(f"Error calculating distance: {e}")
    
    # Fallback to mock if geocoding fails
    return round(random.uniform(2.0, 15.0), 2), origin_str, dest_str

@login_required
def search_location(request):
    """Search for a location using geopy and return the best match."""
    query = request.GET.get('q')
    if not query:
        return JsonResponse({'error': 'Query is required'}, status=400)
    
    try:
        geolocator = Nominatim(user_agent="ride_hailing_premium_app", timeout=10)
        location = geolocator.geocode(query)
        if location:
            return JsonResponse({
                'address': location.address,
                'lat': location.latitude,
                'lon': location.longitude
            })
        return JsonResponse({'error': 'Location not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@login_required
def index(request):
    """Render the ride-hailing booking page."""
    from notifications.utils import create_notification # Late import
    user_type = request.user.profile.user_type
    
    if user_type in ['DRIVER', 'SERVICE_CENTRE']:
        # Show feed of available rides to drivers/service centres
        available_rides = Ride.objects.filter(status='REQUESTED').order_by('-requested_at')
        return render(request, 'ride_hailing/index.html', {
            'available_rides': available_rides,
            'is_provider': True
        })

    if request.method == 'POST':
        origin = request.POST.get('origin')
        destination = request.POST.get('destination')
        vehicle_type = request.POST.get('vehicle_type', 'CAR')
        
        if origin and destination:
            try:
                # Use real distance calculation
                distance, _, _ = calculate_real_distance(origin, destination)
                
                # Fare calculation: 
                # Car: Min 60, after 2km +15/km
                # Bike: Min 30, after 2km +10/km
                if vehicle_type == 'CAR':
                    fare = 60 + (max(0, float(distance) - 2) * 15)
                else:
                    fare = 30 + (max(0, float(distance) - 2) * 10)
                
                fare = round(fare, 2)

                Ride.objects.create(
                    rider=request.user,
                    origin=origin,
                    destination=destination,
                    vehicle_type=vehicle_type,
                    distance=distance,
                    fare=fare,
                    status='REQUESTED',
                    requested_at=timezone.now()
                )
                create_notification(request.user, "Ride Requested", f"Your ride to {destination} has been requested.")
                messages.success(request, f"Ride requested successfully! Estimated fare: ₹{fare:.2f}")
                return redirect('ride_history')
            except Exception as e:
                messages.error(request, f"Error requesting ride: {str(e)}")
            
    return render(request, 'ride_hailing/index.html')

@login_required
def estimate_fare(request):
    """Provide a fare estimate based on distance and vehicle type."""
    origin = request.GET.get('origin')
    destination = request.GET.get('destination')
    
    if not origin or not destination:
        return JsonResponse({'error': 'Origin and destination are required'}, status=400)
    
    # Use real distance calculation
    distance, origin_addr, dest_addr = calculate_real_distance(origin, destination)
    
    # Updated fare calculation
    # Car: Min 60, after 2km +15/km
    # Bike: Min 30, after 2km +10/km
    car_fare = 60 + (max(0, float(distance) - 2) * 15)
    bike_fare = 30 + (max(0, float(distance) - 2) * 10)
    
    return JsonResponse({
        'distance': distance,
        'origin_address': origin_addr,
        'destination_address': dest_addr,
        'estimates': [
            {'type': 'BIKE', 'label': 'Bike', 'fare': round(bike_fare, 2)},
            {'type': 'CAR', 'label': 'Car', 'fare': round(car_fare, 2)},
        ]
    })

@login_required
def history(request):
    """Render the user's ride history page."""
    user_type = request.user.profile.user_type
    
    if user_type in ['DRIVER', 'SERVICE_CENTRE']:
        # Service providers see available rides and rides they've picked up
        from django.db.models import Q
        history = Ride.objects.filter(
            Q(status='REQUESTED') | Q(driver__user=request.user)
        ).order_by('-requested_at')
    else:
        history = Ride.objects.filter(rider=request.user).order_by('-requested_at')
        
    return render(request, 'ride_hailing/history.html', {
        'history': history,
        'is_service_provider': user_type in ['DRIVER', 'SERVICE_CENTRE']
    })

@login_required
def simulate_ride_action(request, ride_id):
    """Simulate driver actions for a ride (Accept, Start, Complete, Reject)."""
    try:
        from notifications.utils import create_notification
        ride = Ride.objects.get(id=ride_id)
        user_type = request.user.profile.user_type
        action = request.GET.get('action')
        
        if user_type not in ['DRIVER', 'SERVICE_CENTRE']:
            messages.error(request, "Only service providers can perform these actions.")
            return redirect('ride_history')

        # Simple state machine simulation
        if ride.status == 'REQUESTED':
            if action == 'reject':
                ride.status = 'CANCELLED'
                create_notification(ride.rider, "Ride Cancelled", f"Your ride #{ride.id} was rejected by the provider.")
                messages.warning(request, f"Ride #{ride.id} has been rejected and cancelled.")
            else:
                # Check if this service provider has a driver profile
                from drivers.models import Driver
                driver_profile, _ = Driver.objects.get_or_create(user=request.user, defaults={'license_number': f'LIC-{request.user.id}'})
                
                ride.status = 'ACCEPTED'
                ride.driver = driver_profile
                create_notification(ride.rider, "Ride Accepted", f"Your ride #{ride.id} has been accepted by {request.user.username}.")
                create_notification(request.user, "Ride Assigned", f"You have accepted ride #{ride.id}.")
                messages.success(request, f"You have accepted ride #{ride.id}!")
            
        elif ride.status == 'ACCEPTED':
            if ride.driver.user != request.user:
                messages.error(request, "Only the assigned driver can start this ride.")
                return redirect('ride_history')
            ride.status = 'STARTED'
            ride.started_at = timezone.now()
            create_notification(ride.rider, "Ride Started", f"Your ride #{ride.id} has started. Have a safe journey!")
            messages.info(request, f"Ride #{ride.id} has started!")
            
        elif ride.status == 'STARTED':
            if ride.driver.user != request.user:
                messages.error(request, "Only the assigned driver can complete this ride.")
                return redirect('ride_history')
            ride.status = 'COMPLETED'
            ride.finished_at = timezone.now()
            create_notification(ride.rider, "Ride Completed", f"Your ride #{ride.id} is complete. Please complete payment.")
            messages.success(request, f"Ride #{ride.id} has been completed. Well done!")
        
        ride.save()
    except Ride.DoesNotExist:
        messages.error(request, "Ride not found.")
    
    return redirect('ride_history')


class RideViewSet(viewsets.ModelViewSet):
    queryset = Ride.objects.all()
    serializer_class = RideSerializer
    permission_classes = [permissions.AllowAny]

@login_required
def submit_ride_feedback(request, ride_id):
    if request.method == 'POST':
        ride = get_object_or_404(Ride, id=ride_id, rider=request.user)
        try:
            rating = int(request.POST.get('rating'))
            feedback = request.POST.get('feedback')
            
            if 1 <= rating <= 5:
                ride.rating = rating
                ride.feedback = feedback
                ride.save()
                messages.success(request, "Thank you for your feedback!")
                
                # Notify driver
                if ride.driver:
                    from notifications.utils import create_notification
                    create_notification(ride.driver.user, "New Rating Received", f"You received a {rating}-star rating for Ride #{ride.id}.")
            else:
                messages.error(request, "Invalid rating.")
        except ValueError:
            messages.error(request, "Invalid input.")
            
    return redirect('ride_history')
