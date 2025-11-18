# Multi-Tenant Django Application - Admin Configuration
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, Organization, Trainer, Course, Enrollment, Newsletter, ContactMessage

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    """Organization admin - only in master database"""
    list_display = ['name', 'slug', 'contact_email', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'contact_email']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at']

@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom User admin"""
    list_display = ['email', 'first_name', 'last_name', 'role', 'organization_id', 'is_active', 'created_at']
    list_filter = ['role', 'is_active', 'is_verified', 'created_at']
    search_fields = ['email', 'first_name', 'last_name']
    ordering = ['-created_at']
    
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Organization Info', {
            'fields': ('organization_id', 'role', 'phone', 'avatar', 'is_verified')
        }),
    )
    
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Organization Info', {
            'fields': ('email', 'first_name', 'last_name', 'organization_id', 'role')
        }),
    )

@admin.register(Trainer)
class TrainerAdmin(admin.ModelAdmin):
    """Trainer admin"""
    list_display = ['user', 'expertise', 'experience_years', 'rating', 'is_active']
    list_filter = ['is_active', 'experience_years', 'created_at']
    search_fields = ['user__first_name', 'user__last_name', 'user__email', 'expertise']
    readonly_fields = ['created_at']

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    """Course admin"""
    list_display = ['title', 'trainer', 'price', 'difficulty_level', 'available_seats', 'is_active', 'created_at']
    list_filter = ['difficulty_level', 'is_active', 'is_featured', 'created_at']
    search_fields = ['title', 'trainer__user__first_name', 'trainer__user__last_name']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'slug', 'trainer', 'description', 'short_description')
        }),
        ('Pricing', {
            'fields': ('price', 'discount_price')
        }),
        ('Course Details', {
            'fields': ('image', 'difficulty_level', 'duration_weeks', 'available_seats')
        }),
        ('Schedule', {
            'fields': ('start_date', 'end_date', 'schedule_days', 'schedule_start', 'schedule_end')
        }),
        ('Status', {
            'fields': ('is_active', 'is_featured')
        }),
    )

@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    """Enrollment admin"""
    list_display = ['user', 'course', 'status', 'progress', 'enrolled_date']
    list_filter = ['status', 'is_active', 'enrolled_date']
    search_fields = ['user__first_name', 'user__last_name', 'user__email', 'course__title']
    readonly_fields = ['enrolled_date']

@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    """Newsletter admin"""
    list_display = ['email', 'is_active', 'subscribed_date']
    list_filter = ['is_active', 'subscribed_date']
    search_fields = ['email']
    readonly_fields = ['subscribed_date']

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    """Contact message admin"""
    list_display = ['name', 'email', 'subject', 'is_read', 'created_at']
    list_filter = ['is_read', 'created_at']
    search_fields = ['name', 'email', 'subject']
    readonly_fields = ['created_at']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
    mark_as_read.short_description = "Mark selected messages as read"
    
    actions = [mark_as_read]