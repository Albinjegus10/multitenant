# management/commands/create_sample_organizations.py
from django.core.management.base import BaseCommand
from basic.models import Organization

class Command(BaseCommand):
    help = 'Create sample organizations for testing subscriptions'

    def handle(self, *args, **options):
        organizations = [
            {
                'name': 'TechEdu Academy',
                'slug': 'techedu-academy',
                'domain': 'techedu.example.com',
                'contact_email': 'admin@techedu.example.com',
                'contact_phone': '+1-555-0101',
                'address': '123 Tech Street, Silicon Valley, CA 94000',
                'primary_color': '#007bff',
                'secondary_color': '#6c757d',
                'is_active': True,
            },
            {
                'name': 'Global Learning Institute',
                'slug': 'global-learning-institute',
                'domain': 'gli.example.com',
                'contact_email': 'contact@gli.example.com',
                'contact_phone': '+1-555-0202',
                'address': '456 Education Ave, New York, NY 10001',
                'primary_color': '#28a745',
                'secondary_color': '#ffc107',
                'is_active': True,
            },
            {
                'name': 'Future Skills University',
                'slug': 'future-skills-university',
                'domain': 'fsu.example.com',
                'contact_email': 'info@fsu.example.com',
                'contact_phone': '+1-555-0303',
                'address': '789 Innovation Blvd, Austin, TX 73301',
                'primary_color': '#dc3545',
                'secondary_color': '#17a2b8',
                'is_active': True,
            }
        ]

        for org_data in organizations:
            org, created = Organization.objects.using('default').get_or_create(
                slug=org_data['slug'],
                defaults=org_data
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'[+] Created organization: {org.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'[!] Organization already exists: {org.name}')
                )

        self.stdout.write(
            self.style.SUCCESS('\n[SUCCESS] Sample organizations created!')
        )