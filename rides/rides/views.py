from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import login
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from ride_hailing.models import Profile, Ride
from vehicles.models import Vehicle
from drivers.models import Driver
from services.models import ServiceAppointment

def home_view(request):
    context = {}
    if request.user.is_authenticated:
        # Ensure profile exists
        profile, created = Profile.objects.get_or_create(user=request.user)
        
        if request.user.is_staff:
            context['live_vehicles'] = Vehicle.objects.count()
            context['active_drivers'] = Driver.objects.count()
            context['pending_services'] = ServiceAppointment.objects.exclude(status__in=['completed', 'cancelled']).count()
            context['total_users'] = User.objects.count()
            
            from payments.models import Transaction
            context['total_revenue'] = float(Transaction.objects.filter(status='COMPLETED').aggregate(total=Sum('amount'))['total'] or 0)
            context['total_rides_count'] = Ride.objects.count()
        elif profile.user_type == 'DRIVER':
            context['is_driver'] = True
            context['available_rides'] = Ride.objects.filter(status='REQUESTED').count()
            assigned_rides = Ride.objects.filter(driver__user=request.user, status__in=['ACCEPTED', 'STARTED'])
            context['active_rides_count'] = assigned_rides.count()
            completed_rides = Ride.objects.filter(driver__user=request.user, status='COMPLETED')
            context['total_earnings'] = float(completed_rides.aggregate(total=Sum('fare'))['total'] or 0)
            context['total_rides'] = completed_rides.count()
        elif profile.user_type == 'SERVICE_CENTRE':
            context['is_service_centre'] = True
            context['available_services'] = ServiceAppointment.objects.filter(status='scheduled', provider__isnull=True).count()
            assigned_services = ServiceAppointment.objects.filter(provider=request.user, status='in_progress')
            context['active_services_count'] = assigned_services.count()
            completed_services = ServiceAppointment.objects.filter(provider=request.user, status='completed')
            # Mock service earning: $40 per service
            context['total_earnings'] = completed_services.count() * 40
            context['total_services'] = completed_services.count()
        else:
            # Rider Stats
            rides = Ride.objects.filter(rider=request.user)
            completed_rides = rides.filter(status='COMPLETED')
            context['total_journeys'] = completed_rides.count()
            
            total_distance = completed_rides.aggregate(dist=Sum('distance'))['dist'] or 0
            # Reward points: 10 points per km, or 50 points per ride if distance is 0
            context['reward_points'] = int(total_distance * 10) or (context['total_journeys'] * 50)
            # Saved locations: unique destinations
            context['saved_locations'] = completed_rides.values('destination').distinct().count()
            
    return render(request, 'home.html', context)


def register_view(request):
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone_number = request.POST.get('phone_number')
        address = request.POST.get('address')
        bio = request.POST.get('bio')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        if password != confirm_password:
            messages.error(request, "Passwords do not match.")
            return render(request, 'register.html')

        if User.objects.filter(username=email).exists():
            messages.error(request, "A user with this email already exists.")
            return render(request, 'register.html')

        try:
            # Using email as username for simplicity or we can generate one
            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name
            )
            
            # Update profile with additional info
            # The profile is created automatically via signals in ride_hailing.models
            profile = user.profile
            
            base_role = request.POST.get('base_role', 'user')
            if base_role == 'user':
                profile.user_type = 'RIDER'
            else:
                profile.user_type = request.POST.get('user_type', 'DRIVER')
                
            profile.phone_number = phone_number
            profile.address = address
            profile.bio = bio
            profile.save()
            
            if profile.user_type == 'DRIVER':
                # Automatically create a Driver entry so they can participate in rides
                Driver.objects.get_or_create(user=user, defaults={'license_number': f'LIC-{user.id}'})
            elif profile.user_type == 'SERVICE_CENTRE':
                # Logic for service centres could go here
                pass

            messages.success(request, "Registration successful! Please log in with your credentials.")
            return redirect('login')
        except Exception as e:
            messages.error(request, f"Error creating account: {str(e)}")
            return render(request, 'register.html')
            
    return render(request, 'register.html')

@login_required
def profile_view(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        user.save()
        
        profile = user.profile
        profile.phone_number = request.POST.get('phone_number', profile.phone_number)
        profile.address = request.POST.get('address', profile.address)
        profile.bio = request.POST.get('bio', profile.bio)
        profile.save()
        
        messages.success(request, "Profile updated successfully!")
        return redirect('profile')
        
    return render(request, 'profile.html')

def about_view(request):
    return render(request, 'about.html')

