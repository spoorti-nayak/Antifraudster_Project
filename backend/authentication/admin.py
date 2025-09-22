from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'company', 'role', 'status', 'date_joined']
    list_filter = ['role', 'status', 'date_joined']
    search_fields = ['username', 'email', 'company']
    
    fieldsets = UserAdmin.fieldsets + (
        ('Custom Fields', {
            'fields': ('company', 'role', 'status', 'phone_number')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Custom Fields', {
            'fields': ('company', 'role', 'phone_number')
        }),
    )
