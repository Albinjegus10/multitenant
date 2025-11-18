# Multi-Tenant Django Application - Authentication Backend
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth import get_user_model
from .middleware import set_current_tenant

User = get_user_model()

class MultiTenantAuthBackend(ModelBackend):
    """
    Multi-tenant authentication backend that handles organization context
    All users are stored in default database for centralized authentication
    """
    
    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Authenticate user with email and password
        """
        if username is None:
            username = kwargs.get(User.USERNAME_FIELD)
        
        if username is None or password is None:
            return None
        
        try:
            # All users are in default database
            user = User.objects.using('default').get(email=username)
        except User.DoesNotExist:
            # Run the default password hasher once to reduce the timing
            # difference between an existing and a nonexistent user
            User().set_password(password)
            return None
        
        # Check password
        if user.check_password(password) and self.user_can_authenticate(user):
            # Set tenant context if user has organization
            if user.organization_id:
                try:
                    from .models import Organization
                    tenant = Organization.objects.using('default').get(
                        id=user.organization_id, is_active=True
                    )
                    set_current_tenant(tenant)
                except Organization.DoesNotExist:
                    pass
            
            return user
        
        return None
    
    def get_user(self, user_id):
        """
        Get user by ID from default database
        """
        try:
            user = User.objects.using('default').get(pk=user_id)
            if self.user_can_authenticate(user):
                # Set tenant context if user has organization
                if user.organization_id:
                    try:
                        from .models import Organization
                        tenant = Organization.objects.using('default').get(
                            id=user.organization_id, is_active=True
                        )
                        set_current_tenant(tenant)
                    except Organization.DoesNotExist:
                        pass
                return user
        except User.DoesNotExist:
            return None
        
        return None