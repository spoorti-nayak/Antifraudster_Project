# vendors/serializers.py
from rest_framework import serializers
from .models import VendorProfile, VendorSettings, Transaction, FraudAlert

class VendorProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)
    company = serializers.CharField(source='user.company', read_only=True)
    
    class Meta:
        model = VendorProfile
        fields = [
            'id', 'username', 'email', 'company', 'website_url', 
            'domain_verified', 'api_key', 'api_requests_today',
            'total_requests', 'integration_status', 'last_api_call',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'username', 'email', 'company', 'api_key', 
            'domain_verified', 'api_requests_today', 'total_requests',
            'last_api_call', 'created_at', 'updated_at'
        ]

class VendorSettingsSerializer(serializers.ModelSerializer):
    alert_threshold_display = serializers.CharField(source='get_alert_threshold_display', read_only=True)
    log_level_display = serializers.CharField(source='get_log_level_display', read_only=True)
    
    class Meta:
        model = VendorSettings
        fields = [
            'id', 'email_notifications', 'webhook_notifications', 
            'realtime_notifications', 'alert_threshold', 'alert_threshold_display',
            'require_api_key', 'ip_whitelist', 'rate_limit_per_hour', 
            'encryption_enabled', 'webhook_url', 'timeout_ms', 
            'retry_attempts', 'log_level', 'log_level_display',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

class TransactionSerializer(serializers.ModelSerializer):
    vendor_name = serializers.CharField(source='vendor.user.company', read_only=True)
    
    class Meta:
        model = Transaction
        fields = [
            'id', 'vendor_name', 'transaction_id', 'amount', 'currency',
            'customer_email', 'customer_ip', 'payment_method', 'billing_country',
            'fraud_score', 'status', 'risk_factors', 'created_at'
        ]
        read_only_fields = ['id', 'vendor_name', 'created_at']

class FraudAnalysisSerializer(serializers.Serializer):
    """Serializer for fraud analysis requests"""
    transaction_id = serializers.CharField(max_length=100)
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField(max_length=3, default='USD')
    customer_email = serializers.EmailField()
    customer_ip = serializers.IPAddressField()
    payment_method = serializers.CharField(max_length=50)
    billing_country = serializers.CharField(max_length=2, default='US')
    device_fingerprint = serializers.CharField(required=False, allow_blank=True)
    user_agent = serializers.CharField(required=False, allow_blank=True)
    referrer = serializers.URLField(required=False, allow_blank=True)

class FraudAlertSerializer(serializers.ModelSerializer):
    vendor_name = serializers.CharField(source='vendor.user.company', read_only=True)
    transaction_id = serializers.CharField(source='transaction.transaction_id', read_only=True)
    transaction_amount = serializers.DecimalField(
        source='transaction.amount', 
        max_digits=12, 
        decimal_places=2, 
        read_only=True
    )
    
    class Meta:
        model = FraudAlert
        fields = [
            'id', 'vendor_name', 'transaction_id', 'transaction_amount',
            'alert_type', 'severity', 'message', 'description', 'status',
            'resolved_by', 'resolution_notes', 'resolved_at', 'created_at'
        ]
        read_only_fields = ['id', 'vendor_name', 'transaction_id', 'transaction_amount', 'created_at']