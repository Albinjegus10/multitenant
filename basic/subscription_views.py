# Subscription Management Views
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import SubscriptionPlan, Subscription, Organization

@login_required
def subscription_plans(request):
    """Display available subscription plans"""
    plans = SubscriptionPlan.objects.using('default').filter(is_active=True).order_by('price_monthly')
    
    # Get current subscription if user has organization
    current_subscription = None
    if request.user.organization_id:
        try:
            org = Organization.objects.using('default').get(id=request.user.organization_id)
            current_subscription = getattr(org, 'subscription', None)
        except Organization.DoesNotExist:
            pass
    
    context = {
        'plans': plans,
        'current_subscription': current_subscription,
    }
    
    return render(request, 'subscription/plans.html', context)

@login_required
def select_plan(request, plan_id):
    """Select a subscription plan"""
    if request.user.role != 'admin' or not request.user.organization_id:
        messages.error(request, 'Only organization admins can manage subscriptions.')
        return redirect('subscription_plans')
    
    plan = get_object_or_404(SubscriptionPlan.objects.using('default'), id=plan_id, is_active=True)
    
    if request.method == 'POST':
        billing_cycle = request.POST.get('billing_cycle', 'monthly')
        
        try:
            org = Organization.objects.using('default').get(id=request.user.organization_id)
            
            # Calculate end date
            if billing_cycle == 'yearly':
                end_date = timezone.now() + timedelta(days=365)
                price = plan.price_yearly
            else:
                end_date = timezone.now() + timedelta(days=30)
                price = plan.price_monthly
            
            # Create or update subscription
            subscription, created = Subscription.objects.using('default').get_or_create(
                organization=org,
                defaults={
                    'plan': plan,
                    'billing_cycle': billing_cycle,
                    'status': 'pending',
                    'end_date': end_date,
                }
            )
            
            if not created:
                subscription.plan = plan
                subscription.billing_cycle = billing_cycle
                subscription.status = 'pending'
                subscription.end_date = end_date
                subscription.save()
            
            messages.success(request, f'Subscription plan selected: {plan.name}')
            return redirect('subscription_details')
            
        except Organization.DoesNotExist:
            messages.error(request, 'Organization not found.')
            return redirect('subscription_plans')
    
    context = {
        'plan': plan,
    }
    
    return render(request, 'subscription/select_plan.html', context)

@login_required
def subscription_details(request):
    """View current subscription details"""
    if not request.user.organization_id:
        messages.error(request, 'No organization found.')
        return redirect('home')
    
    try:
        org = Organization.objects.using('default').get(id=request.user.organization_id)
        subscription = getattr(org, 'subscription', None)
        
        if not subscription:
            messages.info(request, 'No active subscription found.')
            return redirect('subscription_plans')
        
        context = {
            'subscription': subscription,
            'organization': org,
        }
        
        return render(request, 'subscription/details.html', context)
        
    except Organization.DoesNotExist:
        messages.error(request, 'Organization not found.')
        return redirect('home')

@login_required
def change_plan(request):
    """Change subscription plan"""
    if request.user.role != 'admin' or not request.user.organization_id:
        messages.error(request, 'Only organization admins can manage subscriptions.')
        return redirect('subscription_details')
    
    try:
        org = Organization.objects.using('default').get(id=request.user.organization_id)
        current_subscription = getattr(org, 'subscription', None)
        
        if not current_subscription:
            messages.error(request, 'No current subscription found.')
            return redirect('subscription_plans')
        
        plans = SubscriptionPlan.objects.using('default').filter(is_active=True).order_by('price_monthly')
        
        if request.method == 'POST':
            new_plan_id = request.POST.get('plan_id')
            billing_cycle = request.POST.get('billing_cycle', current_subscription.billing_cycle)
            
            new_plan = get_object_or_404(SubscriptionPlan.objects.using('default'), id=new_plan_id, is_active=True)
            
            # Update subscription
            current_subscription.plan = new_plan
            current_subscription.billing_cycle = billing_cycle
            current_subscription.status = 'pending'  # May need approval for plan changes
            current_subscription.save()
            
            messages.success(request, f'Subscription changed to {new_plan.name}')
            return redirect('subscription_details')
        
        context = {
            'current_subscription': current_subscription,
            'plans': plans,
        }
        
        return render(request, 'subscription/change_plan.html', context)
        
    except Organization.DoesNotExist:
        messages.error(request, 'Organization not found.')
        return redirect('home')

@login_required
def admin_subscriptions(request):
    """Manage subscriptions (SuperAdmin only)"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    subscriptions = Subscription.objects.using('default').select_related('organization', 'plan').order_by('-created_at')
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        subscriptions = subscriptions.filter(status=status_filter)
    
    context = {
        'subscriptions': subscriptions,
        'status_filter': status_filter,
    }
    
    return render(request, 'superadmin/subscriptions.html', context)

@login_required
def update_subscription_status(request, subscription_id):
    """Update subscription status (SuperAdmin only)"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    subscription = get_object_or_404(Subscription.objects.using('default'), id=subscription_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in ['active', 'expired', 'cancelled', 'trial', 'pending']:
            subscription.status = new_status
            subscription.save()
            
            messages.success(request, f'Subscription status updated to {new_status}.')
        else:
            messages.error(request, 'Invalid status.')
    
    return redirect('admin_subscriptions')