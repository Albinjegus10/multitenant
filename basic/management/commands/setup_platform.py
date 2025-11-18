from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from basic.models import SubscriptionPlan, User

class Command(BaseCommand):
    help = 'Setup initial platform data (superuser and subscription plans)'

    def add_arguments(self, parser):
        parser.add_argument('--email', type=str, help='Superuser email')
        parser.add_argument('--password', type=str, help='Superuser password')

    def handle(self, *args, **options):
        self.stdout.write('Setting up Multi-Tenant Educational Platform...')
        
        # Create superuser
        email = options.get('email') or 'admin@platform.com'
        password = options.get('password') or 'admin123'
        
        if not User.objects.using('default').filter(email=email).exists():
            superuser = User.objects.db_manager('default').create_superuser(
                username='superadmin',
                email=email,
                password=password,
                first_name='Super',
                last_name='Admin',
                role='admin'
            )
            self.stdout.write(f'SUCCESS: Superuser created: {email}')
        else:
            self.stdout.write(f'SUCCESS: Superuser already exists: {email}')
        
        # Create subscription plans
        plans = [
            {
                'name': 'Basic',
                'slug': 'basic',
                'price_monthly': 29.99,
                'price_yearly': 299.99,
                'max_students': 50,
                'max_trainers': 5,
                'max_courses': 10,
                'max_organizations': 1,
                'trial_days': 14,
                'features': {
                    'courses': True,
                    'assignments': True,
                    'attendance': True,
                    'reports': 'basic',
                    'storage': '5GB',
                    'support': 'email'
                }
            },
            {
                'name': 'Professional',
                'slug': 'professional',
                'price_monthly': 79.99,
                'price_yearly': 799.99,
                'max_students': 200,
                'max_trainers': 20,
                'max_courses': 50,
                'max_organizations': 3,
                'trial_days': 14,
                'is_popular': True,
                'features': {
                    'courses': True,
                    'assignments': True,
                    'attendance': True,
                    'reports': 'advanced',
                    'storage': '50GB',
                    'support': 'priority',
                    'custom_branding': True,
                    'api_access': True
                }
            },
            {
                'name': 'Enterprise',
                'slug': 'enterprise',
                'price_monthly': 199.99,
                'price_yearly': 1999.99,
                'max_students': 1000,
                'max_trainers': 100,
                'max_courses': 200,
                'max_organizations': 10,
                'trial_days': 30,
                'features': {
                    'courses': True,
                    'assignments': True,
                    'attendance': True,
                    'reports': 'enterprise',
                    'storage': 'unlimited',
                    'support': '24/7',
                    'custom_branding': True,
                    'api_access': True,
                    'sso': True,
                    'white_label': True
                }
            }
        ]
        
        for plan_data in plans:
            plan, created = SubscriptionPlan.objects.using('default').get_or_create(
                slug=plan_data['slug'],
                defaults=plan_data
            )
            if created:
                self.stdout.write(f'SUCCESS: Created subscription plan: {plan.name}')
            else:
                self.stdout.write(f'SUCCESS: Subscription plan exists: {plan.name}')
        
        self.stdout.write('\n' + '='*50)
        self.stdout.write('Platform setup complete!')
        self.stdout.write('='*50)
        self.stdout.write(f'Superuser: {email}')
        self.stdout.write(f'Password: {password}')
        self.stdout.write('Access: http://127.0.0.1:8000/superadmin/')
        self.stdout.write('='*50)