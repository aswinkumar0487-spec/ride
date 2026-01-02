from rest_framework import viewsets, permissions
from .models import Vehicle
from .serializers import VehicleSerializer
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages


def index(request):
    """Render a simple vehicles UI page."""
    vehicles = Vehicle.objects.select_related('owner').all()
    context = {
        'vehicles': vehicles,
        'total_count': vehicles.count(),
        'active_count': vehicles.count() # Mocking active status
    }
    return render(request, 'vehicles/index.html', context)


@login_required
def my_vehicles(request):
    if request.method == 'POST':
        make = request.POST.get('make')
        model = request.POST.get('model')
        year = request.POST.get('year')
        plate_number = request.POST.get('plate_number')

        try:
            Vehicle.objects.create(
                owner=request.user,
                make=make,
                model=model,
                year=year,
                plate_number=plate_number
            )
            messages.success(request, "Vehicle registered successfully!")
            return redirect('my_vehicles')
        except Exception as e:
            messages.error(request, f"Error registering vehicle: {str(e)}")

    vehicles = Vehicle.objects.filter(owner=request.user)
    return render(request, 'vehicles/my_vehicles.html', {'vehicles': vehicles})


class VehicleViewSet(viewsets.ModelViewSet):
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    permission_classes = [permissions.AllowAny]
