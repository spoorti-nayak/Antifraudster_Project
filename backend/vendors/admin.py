from django.contrib import admin
from .models import VendorProfile, VendorSettings, Transaction, FraudAlert

@admin.register(VendorProfile)
class VendorProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'website_url', 'integration_status', 'total_requests', 'created_at']
    list_filter = ['integration_status', 'domain_verified', 'created_at']
    search_fields = ['user__username', 'user__company', 'website_url']
    readonly_fields = ['api_key', 'api_requests_today', 'total_requests', 'created_at', 'updated_at']

@admin.register(VendorSettings)
class VendorSettingsAdmin(admin.ModelAdmin):
    list_display = ['vendor', 'alert_threshold', 'rate_limit_per_hour', 'email_notifications']
    list_filter = ['alert_threshold', 'email_notifications', 'realtime_notifications']
    search_fields = ['vendor__user__company']

@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_id', 'vendor', 'amount', 'status', 'fraud_score', 'created_at']
    list_filter = ['status', 'payment_method', 'currency', 'created_at']
    search_fields = ['transaction_id', 'customer_email', 'vendor__user__company']
    readonly_fields = ['created_at', 'updated_at']
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('vendor__user')

@admin.register(FraudAlert)
class FraudAlertAdmin(admin.ModelAdmin):
    list_display = ['vendor', 'alert_type', 'severity', 'status', 'created_at']
    list_filter = ['severity', 'status', 'alert_type', 'created_at']
    search_fields = ['vendor__user__company', 'message']
    readonly_fields = ['created_at', 'updated_at']
