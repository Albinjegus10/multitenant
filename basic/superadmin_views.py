# SuperAdmin Views - Multi-Tenant Management
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from .models import User, Organization, Subscription, SubscriptionPlan
from django.db import connections

@login_required
def superadmin_dashboard(request):
    """SuperAdmin dashboard with system overview"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied. Superuser privileges required.')
        return redirect('home')
    
    # Get data from master database
    organizations = Organization.objects.using('default').all()
    pending_admins = User.objects.filter(role='admin', organization_id__isnull=True, is_active=True)
    
    context = {
        'total_organizations': organizations.count(),
        'active_organizations': organizations.filter(is_active=True).count(),
        'pending_admins': pending_admins.count(),
        'recent_organizations': organizations.order_by('-created_at')[:5],
        'recent_pending_admins': pending_admins.order_by('-created_at')[:5],
    }
    
    return render(request, 'superadmin/dashboard.html', context)

@login_required
def organizations_list(request):
    """List all organizations"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    organizations = Organization.objects.using('default').all().order_by('-created_at')
    
    # Search functionality
    search = request.GET.get('search')
    if search:
        organizations = organizations.filter(
            Q(name__icontains=search) |
            Q(contact_email__icontains=search) |
            Q(slug__icontains=search)
        )
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter == 'active':
        organizations = organizations.filter(is_active=True)
    elif status_filter == 'inactive':
        organizations = organizations.filter(is_active=False)
    
    # Pagination
    paginator = Paginator(organizations, 20)
    page = request.GET.get('page')
    organizations = paginator.get_page(page)
    
    context = {
        'organizations': organizations,
        'search': search,
        'status_filter': status_filter,
    }
    
    return render(request, 'superadmin/organizations_list.html', context)

@login_required
def organization_details(request, org_id):
    """View organization details"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    organization = get_object_or_404(Organization.objects.using('default'), id=org_id)
    
    # Get organization users from tenant database
    org_users = User.objects.filter(organization_id=org_id)
    
    context = {
        'organization': organization,
        'total_users': org_users.count(),
        'total_admins': org_users.filter(role='admin').count(),
        'total_trainers': org_users.filter(role='trainer').count(),
        'total_students': org_users.filter(role='student').count(),
        'recent_users': org_users.order_by('-created_at')[:10],
    }
    
    return render(request, 'superadmin/organization_details.html', context)

@login_required
def approve_organization_admin(request, user_id):
    """Approve organization admin and create organization"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    user = get_object_or_404(User, id=user_id, role='admin', organization_id__isnull=True)
    
    if request.method == 'POST':
        org_name = request.POST.get('org_name')
        if org_name:
            # Create organization in master database
            organization = Organization.objects.using('default').create(
                name=org_name,
                contact_email=user.email,
                is_active=True
            )
            
            # Update user's organization
            user.organization_id = organization.id
            user.save()
            
            messages.success(request, f'Organization "{org_name}" created and admin approved!')
            return redirect('superadmin_dashboard')
    
    return render(request, 'superadmin/approve_admin.html', {'user': user})

@login_required
def reject_organization_admin(request, user_id):
    """Reject organization admin request"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    user = get_object_or_404(User, id=user_id, role='admin', organization_id__isnull=True)
    
    if request.method == 'POST':
        reason = request.POST.get('reason', 'No reason provided')
        user.is_active = False
        user.save()
        
        messages.success(request, f'Admin request for {user.email} has been rejected.')
        return redirect('superadmin_dashboard')
    
    return render(request, 'superadmin/reject_admin.html', {'user': user})

@login_required
def admin_subscriptions(request):
    """Manage subscriptions"""
    if not request.user.is_superuser:
        messages.error(request, 'Access denied.')
        return redirect('home')
    
    subscriptions = Subscription.objects.using('default').select_related('organization', 'plan').order_by('-created_at')
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        subscriptions = subscriptions.filter(status=status_filter)
    
    # Pagination
    paginator = Paginator(subscriptions, 20)
    page = request.GET.get('page')
    subscriptions = paginator.get_page(page)
    
    context = {
        'subscriptions': subscriptions,
        'status_filter': status_filter,
    }
    
    return render(request, 'superadmin/subscriptions.html', context)

@login_required
def update_subscription_status(request, subscription_id):
    """Update subscription status"""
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