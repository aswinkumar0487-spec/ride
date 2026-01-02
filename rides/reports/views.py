from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, Avg, Q
from django.utils import timezone
from datetime import timedelta

# Import models
from ride_hailing.models import Ride
from services.models import ServiceAppointment
from payments.models import Transaction
from django.contrib.auth import get_user_model

User = get_user_model()

@login_required
def analytics_dashboard(request):
    if not request.user.is_staff:
        return render(request, 'home.html') # Redirect or show error if not admin

    # --- Time Range (Default to last 30 days for trends, All time for totals) ---
    last_30_days = timezone.now() - timedelta(days=30)

    # --- RIDE METRICS ---
    total_rides = Ride.objects.count()
    rides_completed = Ride.objects.filter(status='COMPLETED').count()
    rides_cancelled = Ride.objects.filter(status__in=['CANCELLED']).count()
    
    # Ride Vehicle Types
    rides_by_type = Ride.objects.values('vehicle_type').annotate(count=Count('id'))
    
    # Ride Ratings
    avg_ride_rating = Ride.objects.filter(rating__gt=0).aggregate(Avg('rating'))['rating__avg'] or 0

    # --- SERVICE METRICS ---
    total_services = ServiceAppointment.objects.count()
    services_completed = ServiceAppointment.objects.filter(status='completed').count()
    
    # Service Types
    services_by_type = ServiceAppointment.objects.values('service_type').annotate(count=Count('id'))
    
    # Service Ratings
    avg_service_rating = ServiceAppointment.objects.filter(rating__gt=0).aggregate(Avg('rating'))['rating__avg'] or 0

    # --- FINANCIAL METRICS ---
    total_revenue = Transaction.objects.filter(status='COMPLETED').aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Revenue Split
    revenue_rides = Transaction.objects.filter(status='COMPLETED', ride__isnull=False).aggregate(Sum('amount'))['amount__sum'] or 0
    revenue_services = Transaction.objects.filter(status='COMPLETED', service__isnull=False).aggregate(Sum('amount'))['amount__sum'] or 0

    # Recent Transactions (Last 5)
    recent_transactions = Transaction.objects.order_by('-created_at')[:5]

    context = {
        'total_rides': total_rides,
        'rides_completed': rides_completed,
        'rides_cancelled': rides_cancelled,
        'rides_by_type': rides_by_type,
        'avg_ride_rating': round(avg_ride_rating, 1),
        
        'total_services': total_services,
        'services_completed': services_completed,
        'services_by_type': services_by_type,
        'avg_service_rating': round(avg_service_rating, 1),
        
        'total_revenue': total_revenue,
        'revenue_rides': revenue_rides,
        'revenue_services': revenue_services,
        
        'recent_transactions': recent_transactions,
    }

    return render(request, 'reports/dashboard.html', context)

from django.contrib import messages
from django.shortcuts import redirect, get_object_or_404

@login_required
def user_management(request):
    if not request.user.is_staff:
        messages.error(request, "Access denied.")
        return redirect('home')
    
    users = User.objects.all().select_related('profile').prefetch_related('vehicles').order_by('-date_joined')
    
    # Filter by Type
    user_type = request.GET.get('type')
    if user_type:
        users = users.filter(profile__user_type=user_type)

    # Search
    search_query = request.GET.get('q')
    if search_query:
        users = users.filter(
            Q(username__icontains=search_query) | 
            Q(email__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query)
        )

    context = {
        'users': users,
        'filter_type': user_type,
        'search_query': search_query
    }
    return render(request, 'reports/users.html', context)

@login_required
def toggle_user_status(request, user_id):
    if not request.user.is_staff:
        return redirect('home')
        
    user_to_mod = get_object_or_404(User, id=user_id)
    
    # prevent modifying self
    if user_to_mod == request.user:
        messages.error(request, "You cannot modify your own status.")
        return redirect('user_management')

    # Toggle active status
    user_to_mod.is_active = not user_to_mod.is_active
    user_to_mod.save()
    
    status = "activated" if user_to_mod.is_active else "deactivated"
    messages.success(request, f"User {user_to_mod.username} has been {status}.")
    
    
    return redirect('user_management')

@login_required
def admin_service_info(request):
    if not request.user.is_staff:
        messages.error(request, "Access denied.")
        return redirect('home')

    services = ServiceAppointment.objects.all().select_related('vehicle', 'vehicle__owner', 'provider').order_by('-scheduled_date')

    # Filters
    status_filter = request.GET.get('status')
    if status_filter:
        services = services.filter(status=status_filter)

    type_filter = request.GET.get('type')
    if type_filter:
        services = services.filter(service_type=type_filter)

    provider_filter = request.GET.get('provider')
    if provider_filter:
        services = services.filter(provider_id=provider_filter)

    search_query = request.GET.get('q')
    if search_query:
        services = services.filter(
            Q(vehicle__owner__username__icontains=search_query) |
            Q(provider__username__icontains=search_query) |
            Q(vehicle__plate_number__icontains=search_query)
        )

    # Get list of providers for dropdown
    providers = User.objects.filter(profile__user_type__in=['DRIVER', 'SERVICE_CENTRE'])

    context = {
        'services': services,
        'providers': providers,
        'status_choices': ServiceAppointment.STATUS_CHOICES,
        'service_types': ServiceAppointment.SERVICE_TYPES,
        'current_status': status_filter,
        'current_type': type_filter,
        'current_provider': int(provider_filter) if provider_filter else None,
        'search_query': search_query,
    }
    return render(request, 'reports/service_info.html', context)
