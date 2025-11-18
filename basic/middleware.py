from django.utils.deprecation import MiddlewareMixin
from django.shortcuts import redirect
from django.contrib import messages
from django.http import Http404
from django.conf import settings
from .db_router import TenantDatabaseManager, set_tenant_db_alias
import threading

# Thread-local storage for tenant context
_thread_locals = threading.local()

def get_current_tenant():
    """Get current tenant from thread-local storage"""
    return getattr(_thread_locals, 'tenant', None)

def set_current_tenant(tenant):
    """Set current tenant in thread-local storage"""
    _thread_locals.tenant = tenant
    # Also switch database context
    TenantDatabaseManager.switch_to_tenant(tenant)

class TenantMiddleware(MiddlewareMixin):
    """
    Tenant middleware - sets tenant context for authenticated users
    Users are stored in default database, other data in tenant databases
    """
    
    def process_request(self, request):
        # Skip middleware for static files and admin
        if (request.path.startswith('/admin/') or 
            request.path.startswith('/static/') or 
            request.path.startswith('/media/')):
            return None
        
        tenant = None
        
        # Try to get user from session to set tenant context
        if hasattr(request, 'session') and '_auth_user_id' in request.session:
            try:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                
                user_id = request.session['_auth_user_id']
                # Get user from default database
                user = User.objects.using('default').get(pk=user_id)
                
                if user and not user.is_superuser and user.organization_id:
                    try:
                        from .models import Organization
                        tenant = Organization.objects.using('default').get(
                            id=user.organization_id, is_active=True
                        )
                    except Organization.DoesNotExist:
                        pass
            except Exception:
                pass
        
        # Set tenant context
        request.tenant = tenant
        set_current_tenant(tenant)
        
        return None
    
    def process_response(self, request, response):
        # Clear tenant context and reset to default database  
        set_current_tenant(None)
        set_tenant_db_alias('default')
        return response

class TenantQuerySetMixin:
    """
    Mixin to automatically filter querysets by tenant
    """
    
    def get_queryset(self):
        queryset = super().get_queryset()
        tenant = get_current_tenant()
        
        # If we have a tenant and the model has organization field, filter by it
        if tenant and hasattr(queryset.model, 'organization'):
            return queryset.filter(organization=tenant)
        
        # For request-based filtering (fallback)
        if hasattr(self, 'request') and hasattr(self.request, 'tenant') and hasattr(queryset.model, 'organization'):
            return queryset.filter(organization=self.request.tenant)
        
        return queryset