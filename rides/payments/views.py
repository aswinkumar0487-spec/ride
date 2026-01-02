from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Transaction
from ride_hailing.models import Ride
from services.models import ServiceAppointment
import uuid

@login_required
def checkout(request, type, id):
    if request.user.profile.user_type in ['DRIVER', 'SERVICE_CENTRE']:
        messages.error(request, "Service providers cannot access the payment gateway.")
        return redirect('home')

    item = None
    amount = 0
    description = ""
    
    if type == 'ride':
        item = get_object_or_404(Ride, id=id, rider=request.user)
        amount = item.fare or 0
        description = f"Ride from {item.origin} to {item.destination}"
    elif type == 'service':
        item = get_object_or_404(ServiceAppointment, id=id, vehicle__owner=request.user)
        # Use the amount allocated by the service provider
        amount = item.amount if item.amount > 0 else 50.00
        description = f"{item.get_service_type_display()} for {item.vehicle}"
    
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method')
        
        # Create a transaction
        transaction = Transaction.objects.create(
            user=request.user,
            ride=item if type == 'ride' else None,
            service=item if type == 'service' else None,
            amount=amount,
            payment_method=payment_method,
            status='COMPLETED', # Simulating successful payment
            transaction_id=str(uuid.uuid4())
        )
        
        # Update item status if needed
        if type == 'ride':
            item.status = 'COMPLETED' # Or keep as is if already completed
            item.save()
        elif type == 'service':
            item.completed = True
            item.status = 'completed'
            item.save()
            
        from notifications.utils import create_notification
        create_notification(request.user, "Payment Successful", f"Payment of ₹{amount} for {type} was successful.")
        
        if type == 'ride' and item.driver:
            create_notification(item.driver.user, "Ride Payment Received", f"Payment of ₹{amount} received for Ride #{item.id}.")
        elif type == 'service' and item.provider:
            create_notification(item.provider, "Service Payment Received", f"Payment of ₹{amount} received for Service #{item.id}.")
            
        messages.success(request, f"Payment of ₹{amount} successful via {payment_method}!")
        return redirect('home')

    context = {
        'item': item,
        'type': type,
        'amount': amount,
        'description': description
    }
    return render(request, 'payments/checkout.html', context)

@login_required
def admin_transactions(request):
    if not request.user.is_staff:
        messages.error(request, "Access denied.")
        return redirect('home')
    
    from django.db.models import Sum
    transactions = Transaction.objects.all().order_by('-created_at')
    
    # Simple aggregation for the dashboard part of this view
    total_volume = transactions.filter(status='COMPLETED').aggregate(total=Sum('amount'))['total'] or 0
    tx_count = transactions.count()
    avg_ticket_size = float(total_volume) / tx_count if tx_count > 0 else 0
    
    context = {
        'transactions': transactions,
        'total_volume': total_volume,
        'recent_failed': transactions.filter(status='FAILED').count(),
        'avg_ticket_size': avg_ticket_size,
    }
    return render(request, 'payments/admin_transactions.html', context)

@login_required
def provider_earnings(request):
    user_type = request.user.profile.user_type
    if user_type not in ['DRIVER', 'SERVICE_CENTRE']:
        messages.error(request, "Only service providers can access the earnings report.")
        return redirect('home')
    
    from django.db.models import Q, Sum
    # Filter transactions where the provider is involved
    transactions = Transaction.objects.filter(
        Q(ride__driver__user=request.user) | Q(service__provider=request.user)
    ).order_by('-created_at')
    
    context = {
        'transactions': transactions,
        'total_earnings': float(transactions.filter(status='COMPLETED').aggregate(total=Sum('amount'))['total'] or 0),
    }
    return render(request, 'payments/provider_earnings.html', context)

