from django.core.management.base import BaseCommand
from django.db import connections, connection
from django.core.management import call_command
from basic.models import Organization

class Command(BaseCommand):
    help = 'Run migrations on tenant databases'

    def add_arguments(self, parser):
        parser.add_argument('--tenant', type=str, help='Specific tenant slug to migrate')
        parser.add_argument('--all', action='store_true', help='Migrate all tenants')

    def handle(self, *args, **options):
        if options['tenant']:
            self.migrate_tenant(options['tenant'])
        elif options['all']:
            self.migrate_all_tenants()
        else:
            self.stdout.write('Use --tenant <slug> or --all')

    def migrate_tenant(self, tenant_slug):
        try:
            org = Organization.objects.get(slug=tenant_slug)
            db_name = f"multisaasedu_{org.slug}"
            
            # Switch to tenant database
            with connections['default'].cursor() as cursor:
                cursor.execute(f"USE {db_name}")
                
                # Run migrations
                self.stdout.write(f'Migrating tenant: {tenant_slug} (DB: {db_name})')
                
                # Create tables that don't exist
                self.create_missing_tables(cursor)
                
                self.stdout.write(f'Migration completed for {tenant_slug}')
                
        except Organization.DoesNotExist:
            self.stdout.write(f'Tenant {tenant_slug} not found')
        except Exception as e:
            self.stdout.write(f'Error migrating {tenant_slug}: {str(e)}')

    def migrate_all_tenants(self):
        organizations = Organization.objects.filter(is_active=True)
        for org in organizations:
            self.migrate_tenant(org.slug)

    def create_missing_tables(self, cursor):
        # Check if OrganizationContent table exists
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
            self.stdout.write('OrganizationContent table created')