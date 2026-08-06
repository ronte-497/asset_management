from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Organization, User

@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'created_at')
    search_fields = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(User)
class CustomUserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'organization', 'role', 'is_staff')
    list_filter = ('role', 'organization', 'is_staff', 'is_superuser')
    search_fields = ('username', 'email', 'phone_number')
    
    # Add custom fields to user edit forms using explicit lists
    fieldsets = list(BaseUserAdmin.fieldsets) + [
        ('Organization & Role Info', {
            'fields': ('organization', 'role', 'phone_number')
        }),
    ]
    add_fieldsets = list(BaseUserAdmin.add_fieldsets) + [
        ('Organization & Role Info', {
            'fields': ('organization', 'role', 'phone_number')
        }),
    ]