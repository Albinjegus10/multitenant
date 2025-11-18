# management/commands/setup_tenant_db.py
from django.core.management.base import BaseCommand
from django.db import connections, transaction
from django.conf import settings
from basic.models import Organization
from basic.db_router import TenantDatabaseManager, get_tenant_db_name
import sys

class Command(BaseCommand):
    help = 'Setup tenant databases for existing organizations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--org-slug',
            type=str,
            help='Setup database for specific organization slug',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Setup databases for all organizations',
        )
        parser.add_argument(
            '--create-sample-data',
            action='store_true',
            help='Create sample data in tenant databases',
        )

    def handle(self, *args, **options):
        if options['org_slug']:
            self.setup_single_tenant(options['org_slug'], options['create_sample_data'])
        elif options['all']:
            self.setup_all_tenants(options['create_sample_data'])
        else:
            self.stdout.write(
                self.style.ERROR('Please specify --org-slug or --all')
            )

    def setup_single_tenant(self, org_slug, create_sample_data=False):
        """Setup database for a single tenant"""
        try:
            org = Organization.objects.using('default').get(slug=org_slug)
            self.stdout.write(f'Setting up database for organization: {org.name}')
            
            tenant_db_alias = TenantDatabaseManager.create_tenant_database(org)
            self.stdout.write(
                self.style.SUCCESS(f'Successfully created database: {tenant_db_alias}')
            )
            
            if create_sample_data:
                self.create_sample_data(org, tenant_db_alias)
                
        except Organization.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'Organization with slug "{org_slug}" not found')
            )
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error setting up tenant database: {e}')
            )

    def setup_all_tenants(self, create_sample_data=False):
        """Setup databases for all organizations"""
        organizations = Organization.objects.using('default').filter(is_active=True)
        
        for org in organizations:
            self.stdout.write(f'Setting up database for: {org.name}')
            try:
                tenant_db_alias = TenantDatabaseManager.create_tenant_database(org)
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Created database: {tenant_db_alias}')
                )
                
                if create_sample_data:
                    self.create_sample_data(org, tenant_db_alias)
                    
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'✗ Error for {org.name}: {e}')
                )

    def create_sample_data(self, organization, tenant_db_alias):
        """Create sample data in tenant database"""
        from basic.models import Category, User, Trainer
        from basic.db_router import set_tenant_db_alias
        
        self.stdout.write(f'Creating sample data for {organization.name}...')
        
        # Switch to tenant database
        original_db = set_tenant_db_alias(tenant_db_alias)
        
        try:
            # Create sample categories
            categories_data = [
                {'name': 'Web Development', 'description': 'Learn web technologies', 'icon': 'fas fa-code'},
                {'name': 'Data Science', 'description': 'Data analysis and ML', 'icon': 'fas fa-chart-bar'},
                {'name': 'Mobile Development', 'description': 'iOS and Android apps', 'icon': 'fas fa-mobile-alt'},
                {'name': 'Digital Marketing', 'description': 'Online marketing strategies', 'icon': 'fas fa-bullhorn'},
            ]
            
            for cat_data in categories_data:
                Category.objects.using(tenant_db_alias).get_or_create(
                    name=cat_data['name'],
                    defaults=cat_data
                )
            
            # Create sample admin user if not exists
            if not User.objects.using(tenant_db_alias).filter(role='admin').exists():
                admin_user = User.objects.using(tenant_db_alias).create_user(
                    username=f'admin_{organization.slug}',
                    email=f'admin@{organization.slug}.com',
                    password='admin123',
                    first_name='Admin',
                    last_name='User',
                    role='admin',
                    organization_id=organization.id,
                    is_active=True
                )
                self.stdout.write(f'Created admin user: {admin_user.email}')
            
            # Create OrganizationContent table if not exists
            self.create_organization_content_table(tenant_db_alias)
            
            self.stdout.write(
                self.style.SUCCESS(f'✓ Sample data created for {organization.name}')
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Error creating sample data: {e}')
            )
        finally:
            # Reset database context
            set_tenant_db_alias(original_db)
    
    def create_organization_content_table(self, tenant_db_alias):
        """Create OrganizationContent table in tenant database"""
        from django.db import connections
        
        with connections[tenant_db_alias].cursor() as cursor:
            # Check if table exists
            cursor.execute("SHOW TABLES LIKE 'basic_organizationcontent'")
            if not cursor.fetchone():
                self.stdout.write('Creating OrganizationContent table...')
                cursor.execute('''
                    CREATE TABLE basic_organizationcontent (
                        id bigint AUTO_INCREMENT NOT NULL PRIMARY KEY,
                        organization_id int NOT NULL UNIQUE,
                        hero_title varchar(200) NOT NULL,
                        hero_subtitle longtext NOT NULL,
                        hero_image varchar(100) NULL,
                        about_title varchar(200) NOT NULL,
                        about_description longtext NOT NULL,
                        about_image varchar(100) NULL,
                        contact_address longtext NOT NULL,
                        contact_phone varchar(20) NOT NULL,
                        contact_email varchar(254) NOT NULL,
                        contact_map_embed longtext NOT NULL,
                        whatsapp_number varchar(20) NOT NULL,
                        whatsapp_message varchar(500) NOT NULL,
                        created_at datetime(6) NOT NULL,
                        updated_at datetime(6) NOT NULL
                    )
                ''')
                self.stdout.write('✓ OrganizationContent table created')