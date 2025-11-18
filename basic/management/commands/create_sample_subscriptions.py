# management/commands/create_sample_subscriptions.py
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from basic.models import SubscriptionPlan, Subscription, Organization

class Command(BaseCommand):
    help = 'Create sample subscription plans and subscriptions'

    def handle(self, *args, **options):
        # Create subscription plans
        self.create_subscription_plans()
        
        # Create sample subscriptions
        self.create_sample_subscriptions()

    def create_subscription_plans(self):
        """Create three sample subscription plans"""
        plans = [
            {
                'name': 'Trial',
                'slug': 'trial',
                'price_monthly': 0.00,
                'price_yearly': 0.00,
                'max_students': 10,
                'max_trainers': 1,
                'max_courses': 3,
                'max_organizations': 1,
                'trial_days': 30,
                'features': {
                    'basic_support': True,
                    'course_management': True,
                    'student_tracking': True,
                    'file_storage_gb': 1,
                    'custom_branding': False,
                    'api_access': False,
                    'analytics': 'basic'
                },
                'is_active': True,
                'is_popular': False,
            },
            {
                'name': 'Professional',
                'slug': 'professional',
                'price_monthly': 49.99,
                'price_yearly': 499.99,
                'max_students': 100,
                'max_trainers': 5,
                'max_courses': 25,
                'max_organizations': 1,
                'trial_days': 14,
                'features': {
                    'basic_support': True,
                    'priority_support': True,
                    'course_management': True,
                    'student_tracking': True,
                    'file_storage_gb': 10,
                    'custom_branding': True,
                    'api_access': True,
                    'analytics': 'advanced',
                    'bulk_operations': True,
                    'email_notifications': True
                },
                'is_active': True,
                'is_popular': True,
            },
            {
                'name': 'Enterprise',
                'slug': 'enterprise',
                'price_monthly': 149.99,
                'price_yearly': 1499.99,
                'max_students': 500,
                'max_trainers': 25,
                'max_courses': 100,
                'max_organizations': 5,
                'trial_days': 30,
                'features': {
                    'basic_support': True,
                    'priority_support': True,
                    'dedicated_support': True,
                    'course_management': True,
                    'student_tracking': True,
                    'file_storage_gb': 100,
                    'custom_branding': True,
                    'white_label': True,
                    'api_access': True,
                    'analytics': 'enterprise',
                    'bulk_operations': True,
                    'email_notifications': True,
                    'sms_notifications': True,
                    'custom_integrations': True,
                    'dedicated_manager': True
                },
                'is_active': True,
                'is_popular': False,
            }
        ]

        for plan_data in plans:
            plan, created = SubscriptionPlan.objects.using('default').get_or_create(
                slug=plan_data['slug'],
                defaults=plan_data
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'[+] Created subscription plan: {plan.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'[!] Plan already exists: {plan.name}')
                )

    def create_sample_subscriptions(self):
        """Create sample subscriptions for existing organizations"""
        
        # Get existing organizations
        organizations = Organization.objects.using('default').all()[:3]
        
        if not organizations:
            self.stdout.write(
                self.style.WARNING('[!] No organizations found. Create organizations first.')
            )
            return

        # Get subscription plans
        trial_plan = SubscriptionPlan.objects.using('default').get(slug='trial')
        professional_plan = SubscriptionPlan.objects.using('default').get(slug='professional')
        enterprise_plan = SubscriptionPlan.objects.using('default').get(slug='enterprise')

        # Sample subscription data
        subscription_data = [
            {
                'plan': trial_plan,
                'billing_cycle': 'monthly',
                'status': 'trial',
                'days_offset': 0,  # Current date
                'duration_days': 30,
                'auto_renew': False,
            },
            {
                'plan': professional_plan,
                'billing_cycle': 'monthly',
                'status': 'active',
                'days_offset': -15,  # Started 15 days ago
                'duration_days': 30,
                'auto_renew': True,
            },
            {
                'plan': enterprise_plan,
                'billing_cycle': 'yearly',
                'status': 'active',
                'days_offset': -90,  # Started 90 days ago
                'duration_days': 365,
                'auto_renew': True,
            }
        ]

        for i, org in enumerate(organizations):
            if i < len(subscription_data):
                sub_data = subscription_data[i]
                
                # Check if subscription already exists
                if hasattr(org, 'subscription'):
                    self.stdout.write(
                        self.style.WARNING(f'[!] Subscription already exists for: {org.name}')
                    )
                    continue

                # Calculate dates
                start_date = timezone.now() + timedelta(days=sub_data['days_offset'])
                end_date = start_date + timedelta(days=sub_data['duration_days'])
                trial_end_date = start_date + timedelta(days=sub_data['plan'].trial_days) if sub_data['status'] == 'trial' else None

                # Create subscription
                subscription = Subscription.objects.using('default').create(
                    organization=org,
                    plan=sub_data['plan'],
                    billing_cycle=sub_data['billing_cycle'],
                    status=sub_data['status'],
                    start_date=start_date,
                    end_date=end_date,
                    trial_end_date=trial_end_date,
                    auto_renew=sub_data['auto_renew']
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f'[+] Created subscription: {org.name} -> {sub_data["plan"].name} '
                        f'({sub_data["status"]}, {sub_data["billing_cycle"]})'
                    )
                )

        self.stdout.write(
            self.style.SUCCESS('\n[SUCCESS] Successfully created sample subscription data!')
        )
        
        # Display summary
        self.display_summary()

    def display_summary(self):
        """Display summary of created data"""
        self.stdout.write(self.style.SUCCESS('\n=== SUMMARY ==='))
        
        # Plans summary
        plans = SubscriptionPlan.objects.using('default').all()
        self.stdout.write(f'Subscription Plans: {plans.count()}')
        for plan in plans:
            self.stdout.write(f'  - {plan.name}: ${plan.price_monthly}/month, ${plan.price_yearly}/year')
        
        # Subscriptions summary
        subscriptions = Subscription.objects.using('default').all()
        self.stdout.write(f'\nActive Subscriptions: {subscriptions.count()}')
        for sub in subscriptions:
            status_symbol = {'trial': '[TRIAL]', 'active': '[ACTIVE]', 'expired': '[EXPIRED]', 'cancelled': '[CANCELLED]'}.get(sub.status, '[UNKNOWN]')
            self.stdout.write(
                f'  {status_symbol} {sub.organization.name}: {sub.plan.name} '
                f'({sub.status}, {sub.days_remaining} days left)'
            )