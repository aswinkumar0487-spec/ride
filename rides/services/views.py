from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets, permissions
from vehicles.models import Vehicle
from .models import ServiceAppointment
from .serializers import ServiceAppointmentSerializer
from django.utils import timezone

from django.contrib import messages

@login_required
def index(request):
    """Render the services UI page with booking and history."""
    if hasattr(request.user, 'profile'):
        user_type = request.user.profile.user_type
    else:
        user_type = None
    user_vehicles = Vehicle.objects.filter(owner=request.user)
    
    if request.method == 'POST':
        vehicle_id = request.POST.get('vehicle_id')
        service_type = request.POST.get('service_type', 'maintenance')
        scheduled_date = request.POST.get('scheduled_date')
        description = request.POST.get('description')
        
        if vehicle_id and scheduled_date:
            from django.utils.dateparse import parse_datetime
            scheduled_dt = parse_datetime(scheduled_date)
            if scheduled_dt and timezone.is_naive(scheduled_dt):
                scheduled_dt = timezone.make_aware(scheduled_dt)
                
            if scheduled_dt and scheduled_dt < timezone.now():
                messages.error(request, "Scheduled date cannot be in the past.")
                return redirect('services_ui')
            
            try:
                vehicle = Vehicle.objects.get(id=vehicle_id, owner=request.user)
                ServiceAppointment.objects.create(
                    vehicle=vehicle,
                    service_type=service_type,
                    scheduled_date=scheduled_dt,
                    description=description
                )
                from notifications.utils import create_notification
                create_notification(request.user, "Service Scheduled", f"Service for {vehicle} scheduled on {scheduled_date}.")
                messages.success(request, "Service appointment scheduled successfully!")
                return redirect('services_ui')
            except Exception as e:
                messages.error(request, f"Error scheduling service: {str(e)}")
    
    if user_type in ['DRIVER', 'SERVICE_CENTRE']:
        # Service providers see only OPEN work (scheduled/in_progress)
        from django.db.models import Q
        active_services = ServiceAppointment.objects.filter(
            Q(status='scheduled', provider__isnull=True) | 
            Q(provider=request.user, status__in=['scheduled', 'in_progress'])
        ).order_by('-scheduled_date')
        history = active_services  # For compatibility
    elif request.user.is_staff:
        # Admin sees all services
        history = ServiceAppointment.objects.all().order_by('-scheduled_date')
        active_services = history.filter(status__in=['scheduled', 'in_progress'])
    else:
        # Regular users see all their services
        history = ServiceAppointment.objects.filter(vehicle__owner=request.user).order_by('-scheduled_date')
        active_services = history.filter(status__in=['scheduled', 'in_progress'])
    
    past_services = []  # Not shown on main page for service providers
    
    context = {
        'vehicles': user_vehicles,
        'active_services': active_services,
        'past_services': past_services,
        'history': active_services if user_type in ['DRIVER', 'SERVICE_CENTRE'] else history,
        'now': timezone.now(),
        'service_types': ServiceAppointment.SERVICE_TYPES,
        'status_choices': ServiceAppointment.STATUS_CHOICES,
        'is_service_provider': user_type in ['DRIVER', 'SERVICE_CENTRE'],
    }
    return render(request, 'services/index.html', context)

@login_required
def simulate_service_action(request, service_id):
    """Simulate service provider actions (Accept, Complete, Update, Reject)."""
    try:
        from notifications.utils import create_notification
        service = ServiceAppointment.objects.get(id=service_id)
        if hasattr(request.user, 'profile'):
            user_type = request.user.profile.user_type
        else:
            user_type = None
            
        # Prioritize action from POST, fallback to GET
        action = request.POST.get('action') or request.GET.get('action')
        estimated_return_time = request.POST.get('estimated_return_time')
        amount = request.POST.get('amount')
        
        if user_type not in ['DRIVER', 'SERVICE_CENTRE']:
            messages.error(request, "Only service providers can perform these actions.")
            return redirect('services_ui')
        
        if service.status == 'scheduled':
            if action == 'reject':
                service.status = 'cancelled'
                create_notification(service.vehicle.owner, "Service Rejected", f"Your service #{service.id} was rejected.")
                messages.warning(request, f"Service #{service.id} has been rejected and cancelled.")
            elif action == 'accept':
                service.provider = request.user
                service.status = 'in_progress'
                service.progress = 20
                if estimated_return_time:
                    from django.utils.dateparse import parse_datetime
                    est_dt = parse_datetime(estimated_return_time)
                    if est_dt and timezone.is_naive(est_dt):
                        est_dt = timezone.make_aware(est_dt)
                    service.estimated_return_time = est_dt
                
                if amount:
                    try:
                        service.amount = float(amount)
                    except ValueError:
                        pass
                
                create_notification(service.vehicle.owner, "Service Accepted", f"Your service #{service.id} has been accepted by {request.user.username}. Est. Return: {service.estimated_return_time or 'TBD'}")
                create_notification(request.user, "Job Accepted", f"You accepted service #{service.id}.")
                messages.success(request, f"Service #{service.id} accepted!")
        
        elif service.status == 'in_progress':
            if service.provider and service.provider != request.user:
                messages.error(request, "This service is assigned to another provider.")
            else:
                if not service.provider:
                    service.provider = request.user
                
                if action == 'update':
                    if estimated_return_time:
                        from django.utils.dateparse import parse_datetime
                        est_dt = parse_datetime(estimated_return_time)
                        if est_dt and timezone.is_naive(est_dt):
                            est_dt = timezone.make_aware(est_dt)
                        service.estimated_return_time = est_dt
                    
                    if amount:
                        try:
                            service.amount = float(amount)
                        except ValueError:
                            pass
                        
                    if service.progress < 100:
                        service.progress += 40
                        if service.progress >= 100:
                            service.progress = 100
                            service.status = 'completed'
                            service.completed = True
                            create_notification(service.vehicle.owner, "Service Completed", f"Service #{service.id} is complete. Final Amount: ₹{service.amount}")
                            messages.success(request, f"Service #{service.id} completed! Final amount: ₹{service.amount}")
                        else:
                            create_notification(service.vehicle.owner, "Service Update", f"Service #{service.id} is {service.progress}% complete. New Est. Return: {service.estimated_return_time or 'TBD'}")
                            messages.info(request, f"Service #{service.id} progress updated to {service.progress}%")
        
        service.save()
    except ServiceAppointment.DoesNotExist:
        messages.error(request, "Service not found.")
    except Exception as e:
        messages.error(request, f"Action failed: {str(e)}")
        
    return redirect('services_ui')

class ServiceAppointmentViewSet(viewsets.ModelViewSet):
    queryset = ServiceAppointment.objects.all()
    serializer_class = ServiceAppointmentSerializer
    permission_classes = [permissions.AllowAny]

@login_required
def submit_service_feedback(request, service_id):
    if request.method == 'POST':
        service = get_object_or_404(ServiceAppointment, id=service_id, vehicle__owner=request.user)
        try:
            rating = int(request.POST.get('rating'))
            feedback = request.POST.get('feedback')
            
            if 1 <= rating <= 5:
                service.rating = rating
                service.feedback = feedback
                service.save()
                messages.success(request, "Thank you for your feedback!")
                
                # Notify provider
                if service.provider:
                    from notifications.utils import create_notification
                    create_notification(service.provider, "New Rating Received", f"You received a {rating}-star rating for Service #{service.id}.")
            else:
                messages.error(request, "Invalid rating.")
        except ValueError:
            messages.error(request, "Invalid input.")
            
    return redirect('services_ui')

@login_required
def service_history(request):
    """Service history page showing completed and cancelled services."""
    if hasattr(request.user, 'profile'):
        user_type = request.user.profile.user_type
    else:
        user_type = None
    
    if user_type in ['DRIVER', 'SERVICE_CENTRE']:
        # Service providers see their completed/cancelled work
        history = ServiceAppointment.objects.filter(
            provider=request.user,
            status__in=['completed', 'cancelled']
        ).order_by('-scheduled_date')
    elif request.user.is_staff:
        # Admin sees all completed/cancelled services
        history = ServiceAppointment.objects.filter(
            status__in=['completed', 'cancelled']
        ).order_by('-scheduled_date')
    else:
        # Regular users see their completed/cancelled services
        history = ServiceAppointment.objects.filter(
            vehicle__owner=request.user,
            status__in=['completed', 'cancelled']
        ).order_by('-scheduled_date')
    
    context = {
        'history': history,
        'service_types': ServiceAppointment.SERVICE_TYPES,
        'status_choices': ServiceAppointment.STATUS_CHOICES,
        'is_service_provider': user_type in ['DRIVER', 'SERVICE_CENTRE'],
    }
    return render(request, 'services/history.html', context)
