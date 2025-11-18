#!/usr/bin/env python
"""
Real Multi-Tenant Setup - No Demo Data
"""

import os
import sys
import django
from pathlib import Path

# Setup Django
BASE_DIR = Path(__file__).resolve().parent
sys.path.append(str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'study.settings')
django.setup()

from django.core.management import execute_from_command_line
from basic.models import SubscriptionPlan

def setup_master_database():
    """Setup master database with migrations"""
    print("Setting up master database...")
    execute_from_command_line(['manage.py', 'migrate', '--database', 'default'])
    print("Master database ready")

def create_subscription_plans():
    """Create subscription plans"""
    print("Creating subscription plans...")
    
    plans = [
        {
            'name': 'Basic',
            'slug': 'basic',
            'price_monthly': 29.99,
            'price_yearly': 299.99,
            'max_students': 50,
            'max_trainers': 3,
            'max_courses': 10,
        },
        {
            'name': 'Professional', 
            'slug': 'professional',
            'price_monthly': 79.99,
            'price_yearly': 799.99,
            'max_students': 200,
            'max_trainers': 10,
            'max_courses': 50,
        },
        {
            'name': 'Enterprise',
            'slug': 'enterprise', 
            'price_monthly': 199.99,
            'price_yearly': 1999.99,
            'max_students': 1000,
            'max_trainers': 50,
            'max_courses': 200,
        }
    ]
    
    for plan_data in plans:
        plan, created = SubscriptionPlan.objects.using('default').get_or_create(
            slug=plan_data['slug'],
            defaults=plan_data
        )
        if created:
            print(f"Created plan: {plan.name}")
        else:
            print(f"Plan exists: {plan.name}")

def main():
    """Main setup function"""
    print("Multi-Tenant System Setup")
    print("=" * 30)
    
    try:
        # Setup master database
        setup_master_database()
        
        # Create subscription plans
        create_subscription_plans()
        
        print("\n" + "=" * 30)
        print("Setup Complete!")
        print("\nNext steps:")
        print("1. Users can register as organization admins")
        print("2. System will auto-create tenant databases")
        print("3. Each organization gets isolated data")
        
    except Exception as e:
        print(f"\nSetup failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()