# db_router.py
from django.conf import settings
from django.db import connections
from django.core.exceptions import ImproperlyConfigured
import threading
import os

# Thread-local storage for current tenant database
_thread_locals = threading.local()

def get_tenant_db_alias():
    """Get current tenant database alias"""
    return getattr(_thread_locals, 'db_alias', 'default')

def set_tenant_db_alias(db_alias):
    """Set current tenant database alias"""
    _thread_locals.db_alias = db_alias

def get_tenant_db_name(tenant_slug):
    """Generate database name for tenant"""
    base_name = settings.DATABASES['default']['NAME']
    return f"{base_name}_{tenant_slug}"

class TenantDatabaseRouter:
    """
    Database router for multi-tenant architecture
    Routes queries to tenant-specific databases
    """
    
    # Models that should always use the default database (shared models)
    SHARED_MODELS = [
        'basic.organization',
        'basic.user',  # Add User to shared models for centralized authentication
        'basic.subscriptionplan', 
        'basic.subscription',
        'basic.paymentgateway',
        'basic.payment',
        'contenttypes.contenttype',
        'auth.permission',
        'sessions.session',
        'admin.logentry',
    ]
    
    def db_for_read(self, model, **hints):
        """Suggest the database to read from"""
        model_name = f"{model._meta.app_label}.{model._meta.model_name}"
        
        # Shared models always use default database
        if model_name in self.SHARED_MODELS:
            return 'default'
        
        # Check if we have a superuser context (always use default for superusers)
        instance = hints.get('instance')
        if instance and hasattr(instance, '_superuser_context'):
            return 'default'
        
        # Get tenant database alias
        tenant_db = get_tenant_db_alias()
        if tenant_db != 'default':
            return tenant_db
        
        return 'default'
    
    def db_for_write(self, model, **hints):
        """Suggest the database to write to"""
        model_name = f"{model._meta.app_label}.{model._meta.model_name}"
        
        # Shared models always use default database
        if model_name in self.SHARED_MODELS:
            return 'default'
        
        # Check if we have a superuser context (always use default for superusers)
        instance = hints.get('instance')
        if instance and hasattr(instance, '_superuser_context'):
            return 'default'
        
        # Get tenant database alias
        tenant_db = get_tenant_db_alias()
        if tenant_db != 'default':
            return tenant_db
        
        return 'default'
    
    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations if models are in the same database"""
        db_set = {'default'}
        tenant_db = get_tenant_db_alias()
        if tenant_db:
            db_set.add(tenant_db)
        
        if obj1._state.db in db_set and obj2._state.db in db_set:
            return True
        return None
    
    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Control which models can be migrated to which databases"""
        model_name_full = f"{app_label}.{model_name}" if model_name else None
        
        # Default database gets shared models and all models during initial setup
        if db == 'default':
            if model_name_full in self.SHARED_MODELS:
                return True
            # Allow all migrations on default during initial setup
            return model_name_full not in self.SHARED_MODELS or not hasattr(settings, 'TENANT_SETUP_MODE')
        
        # Tenant databases get all models except shared ones
        if db.startswith('tenant_'):
            if model_name_full in self.SHARED_MODELS:
                return False
            return True
        
        return None

class TenantDatabaseManager:
    """Manager for tenant database operations"""
    
    @staticmethod
    def create_tenant_database(organization):
        """Create a new database for a tenant"""
        from django.db import connection
        from django.core.management import execute_from_command_line
        import sys
        
        tenant_db_name = get_tenant_db_name(organization.slug)
        
        # Create database
        with connection.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{tenant_db_name}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            # Disable foreign key checks for this session
            cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        
        # Add tenant database to settings
        tenant_db_alias = f"tenant_{organization.slug}"
        default_db = settings.DATABASES['default']
        settings.DATABASES[tenant_db_alias] = {
            'ENGINE': default_db['ENGINE'],
            'NAME': tenant_db_name,
            'USER': default_db['USER'],
            'PASSWORD': default_db['PASSWORD'],
            'HOST': default_db['HOST'],
            'PORT': default_db['PORT'],
            'OPTIONS': default_db.get('OPTIONS', {}),
            'TIME_ZONE': default_db.get('TIME_ZONE'),
            'CONN_MAX_AGE': default_db.get('CONN_MAX_AGE', 0),
            'CONN_HEALTH_CHECKS': default_db.get('CONN_HEALTH_CHECKS', False),
            'AUTOCOMMIT': default_db.get('AUTOCOMMIT', True),
            'ATOMIC_REQUESTS': default_db.get('ATOMIC_REQUESTS', False),
        }
        
        # Set tenant context and run migrations
        set_tenant_db_alias(tenant_db_alias)
        
        try:
            # Run migrations for tenant database with proper error handling
            import subprocess
            import sys
            
            # Use subprocess to avoid Django context issues
            result = subprocess.run([
                sys.executable, 'manage.py', 'migrate', 
                '--database', tenant_db_alias, '--verbosity', '0'
            ], capture_output=True, text=True, cwd=os.getcwd())
            
            if result.returncode != 0:
                print(f"Migration error: {result.stderr}")
                # Try with foreign key checks disabled
                from django.db import connections
                tenant_conn = connections[tenant_db_alias]
                with tenant_conn.cursor() as cursor:
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
                
                # Retry migration
                execute_from_command_line([
                    'manage.py', 'migrate', 
                    '--database', tenant_db_alias
                ])
                
                with tenant_conn.cursor() as cursor:
                    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
            
            return tenant_db_alias
        except Exception as e:
            print(f"Error creating tenant database: {e}")
            raise
        finally:
            # Reset tenant context
            set_tenant_db_alias('default')
    
    @staticmethod
    def delete_tenant_database(organization):
        """Delete tenant database (use with caution!)"""
        from django.db import connection
        
        tenant_db_name = get_tenant_db_name(organization.slug)
        tenant_db_alias = f"tenant_{organization.slug}"
        
        # Drop database
        with connection.cursor() as cursor:
            cursor.execute(f"DROP DATABASE IF EXISTS `{tenant_db_name}`")
        
        # Remove from settings
        if tenant_db_alias in settings.DATABASES:
            del settings.DATABASES[tenant_db_alias]
    
    @staticmethod
    def get_tenant_db_alias(organization):
        """Get database alias for tenant"""
        if not organization:
            return 'default'
        return f"tenant_{organization.slug}"
    
    @staticmethod
    def switch_to_tenant(organization):
        """Switch database context to tenant"""
        if organization:
            tenant_db_alias = TenantDatabaseManager.get_tenant_db_alias(organization)
            
            # Ensure tenant database exists in settings
            if tenant_db_alias not in settings.DATABASES:
                tenant_db_name = get_tenant_db_name(organization.slug)
                default_db = settings.DATABASES['default']
                settings.DATABASES[tenant_db_alias] = {
                    'ENGINE': default_db['ENGINE'],
                    'NAME': tenant_db_name,
                    'USER': default_db['USER'],
                    'PASSWORD': default_db['PASSWORD'],
                    'HOST': default_db['HOST'],
                    'PORT': default_db['PORT'],
                    'OPTIONS': default_db.get('OPTIONS', {}),
                    'TIME_ZONE': default_db.get('TIME_ZONE'),
                    'CONN_MAX_AGE': default_db.get('CONN_MAX_AGE', 0),
                    'CONN_HEALTH_CHECKS': default_db.get('CONN_HEALTH_CHECKS', False),
                    'AUTOCOMMIT': default_db.get('AUTOCOMMIT', True),
                    'ATOMIC_REQUESTS': default_db.get('ATOMIC_REQUESTS', False),
                }
            
            set_tenant_db_alias(tenant_db_alias)
        else:
            set_tenant_db_alias('default')
    
    @staticmethod
    def get_all_tenant_databases():
        """Get list of all tenant database aliases"""
        return [alias for alias in settings.DATABASES.keys() if alias.startswith('tenant_')]

def tenant_db_context(organization):
    """Context manager for tenant database operations"""
    class TenantDBContext:
        def __init__(self, org):
            self.organization = org
            self.original_db = None
        
        def __enter__(self):
            self.original_db = get_tenant_db_alias()
            TenantDatabaseManager.switch_to_tenant(self.organization)
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            set_tenant_db_alias(self.original_db)
    
    return TenantDBContext(organization)