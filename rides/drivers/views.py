from rest_framework import viewsets, permissions
from .models import Driver
from .serializers import DriverSerializer
from django.shortcuts import render


def index(request):
    """Render a simple drivers UI page."""
    drivers = Driver.objects.select_related('user', 'user__profile').all()
    context = {
        'drivers': drivers,
        'total_partners': drivers.count(),
        'online_count': drivers.count() # Mocking online status
    }
    return render(request, 'drivers/index.html', context)


class DriverViewSet(viewsets.ModelViewSet):
    queryset = Driver.objects.all()
    serializer_class = DriverSerializer
    permission_classes = [permissions.AllowAny]
