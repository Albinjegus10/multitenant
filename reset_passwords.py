#!/usr/bin/env python
"""
Reset passwords for testing
"""
import os
import sys
import django

# Setup Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'study.settings')
django.setup()

from basic.models import User, Organization
from basic.db_router import tenant_db_context

def reset_passwords():
    """Reset passwords for all users to 'admin123'"""
    print("Resetting passwords for all users...")
    
    # Reset passwords in default database
    default_users = User.objects.using('default').all()
    for user in default_users:
        user.set_password('admin123')
        user.save(using='default')
        print(f"SUCCESS: Reset password for {user.email} (default DB)")
    
    # Reset passwords in tenant databases
    organizations = Organization.objects.using('default').filter(is_active=True)
    for org in organizations:
        try:
            with tenant_db_context(org):
                tenant_users = User.objects.all()
                for user in tenant_users:
                    user.set_password('admin123')
                    user.save()
                    print(f"SUCCESS: Reset password for {user.email} ({org.name} DB)")
        except Exception as e:
            print(f"ERROR: Error resetting passwords for {org.name}: {e}")
    
    print("\nAll passwords reset to: admin123")

if __name__ == "__main__":
    reset_passwords()