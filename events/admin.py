from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser, Event, Registration


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Role', {'fields': ('role',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role', {'fields': ('email', 'role')}),
    )
    list_display = ('username', 'email', 'first_name', 'last_name', 'role', 'is_staff')
    list_filter = ('role', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('title', 'date', 'time', 'location', 'capacity', 'status', 'created_by', 'created_at')
    list_filter = ('status', 'date', 'location')
    search_fields = ('title', 'description', 'location', 'created_by__username')
    readonly_fields = ('created_at',)
    actions = ['approve_events', 'reject_events']

    @admin.action(description='Approve selected events')
    def approve_events(self, request, queryset):
        queryset.update(status=Event.Status.APPROVED)

    @admin.action(description='Reject selected events')
    def reject_events(self, request, queryset):
        queryset.update(status=Event.Status.REJECTED)


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('user', 'event', 'registered_at')
    list_filter = ('registered_at', 'event')
    search_fields = ('user__username', 'user__email', 'event__title')
