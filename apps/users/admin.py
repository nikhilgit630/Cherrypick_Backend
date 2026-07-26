from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User

# Register your models here.

class UserAdmin(BaseUserAdmin):
    model = User
    list_display = ('email', 'full_name', 'phone_number', 'role', 'is_phone_verified', 'is_identity_verified', 'is_active')
    list_filter = ('role', 'is_active', 'is_phone_verified', 'is_identity_verified')
    search_fields = ('email', 'phone_number', 'full_name')
    ordering = ('-date_joined',)

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('full_name', 'phone_number', 'role')}),
        ('Verification Status', {'fields': ('is_email_verified', 'is_phone_verified', 'is_identity_verified')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'phone_number', 'full_name', 'password1', 'password2', 'role'),
        }),
    )

    readonly_fields = ('date_joined', 'last_login')


admin.site.register(User, UserAdmin)