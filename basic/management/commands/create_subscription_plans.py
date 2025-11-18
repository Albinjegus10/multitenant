# management/commands/create_subscription_plans.py
from django.core.management.base import BaseCommand
from basic.models import SubscriptionPlan

class Command(BaseCommand):
    help = 'Create default subscription plans'

    def handle(self, *args, **options):
        plans = [
            {
                'name': 'Basic',
                'slug': 'basic',
                'price_monthly': 29.99,
                'price_yearly': 299.99,
                'max_students': 50,
                'max_trainers': 3,
                'max_courses': 10,
                'max_organizations': 1,
                'trial_days': 14,
                'features': ['Basic Support', 'Course Management', 'Student Tracking'],
                'is_active': True,
            },
            {
                'name': 'Professional',
                'slug': 'professional',
                'price_monthly': 79.99,
                'price_yearly': 799.99,
                'max_students': 200,
                'max_trainers': 10,
                'max_courses': 50,
                'max_organizations': 3,
                'trial_days': 30,
                'features': ['Priority Support', 'Advanced Analytics', 'Custom Branding', 'API Access'],
                'is_popular': True,
                'is_active': True,
            },
            {
                'name': 'Enterprise',
                'slug': 'enterprise',
                'price_monthly': 199.99,
                'price_yearly': 1999.99,
                'max_students': 1000,
                'max_trainers': 50,
                'max_courses': 200,
                'max_organizations': 10,
                'trial_days': 30,
                'features': ['24/7 Support', 'White Label', 'Custom Integrations', 'Dedicated Manager'],
                'is_active': True,
            }
        ]

        for plan_data in plans:
            plan, created = SubscriptionPlan.objects.using('default').get_or_create(
                slug=plan_data['slug'],
                defaults=plan_data
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created subscription plan: {plan.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Plan already exists: {plan.name}')
                )

        self.stdout.write(
            self.style.SUCCESS('Successfully created/updated subscription plans')
        )