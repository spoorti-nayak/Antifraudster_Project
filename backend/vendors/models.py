import secrets
import string
from django.db import models
from django.conf import settings

def generate_api_key():
    """Generate a secure API key starting with 'vs_'"""
    length = 32
    characters = string.ascii_letters + string.digits
    random_part = ''.join(secrets.choice(characters) for _ in range(length))
    return f"vs_{random_part}"

class VendorProfile(models.Model):
    INTEGRATION_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('connected', 'Connected'),
        ('verified', 'Verified'),
        ('suspended', 'Suspended'),
    ]
    
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    website_url = models.URLField(blank=True)
    domain_verified = models.BooleanField(default=False)
    api_key = models.CharField(max_length=64, unique=True, default=generate_api_key)
    api_requests_today = models.IntegerField(default=0)
    total_requests = models.IntegerField(default=0)
    integration_status = models.CharField(
        max_length=20, 
        choices=INTEGRATION_STATUS_CHOICES, 
        default='pending'
    )
    last_api_call = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.company} - {self.user.username}"
    
    def regenerate_api_key(self):
        """Generate a new API key"""
        self.api_key = generate_api_key()
        self.save()
        return self.api_key
    
    class Meta:
        db_table = 'vendor_profile'

class VendorSettings(models.Model):
    ALERT_THRESHOLD_CHOICES = [
        ('low', 'Low (30%)'),
        ('medium', 'Medium (60%)'),
        ('high', 'High (80%)'),
    ]
    
    LOG_LEVEL_CHOICES = [
        ('debug', 'Debug'),
        ('info', 'Info'),
        ('warning', 'Warning'),
        ('error', 'Error'),
    ]
    
    vendor = models.OneToOneField(VendorProfile, on_delete=models.CASCADE)
    
    # Notification Settings
    email_notifications = models.BooleanField(default=True)
    webhook_notifications = models.BooleanField(default=False)
    realtime_notifications = models.BooleanField(default=True)
    alert_threshold = models.CharField(
        max_length=10, 
        choices=ALERT_THRESHOLD_CHOICES, 
        default='medium'
    )
    
    # Security Settings
    require_api_key = models.BooleanField(default=True)
    ip_whitelist = models.TextField(blank=True, help_text="Comma-separated IP addresses")
    rate_limit_per_hour = models.IntegerField(default=1000)
    encryption_enabled = models.BooleanField(default=True)
    
    # Integration Settings
    webhook_url = models.URLField(blank=True)
    timeout_ms = models.IntegerField(default=5000)
    retry_attempts = models.IntegerField(default=3)
    log_level = models.CharField(max_length=10, choices=LOG_LEVEL_CHOICES, default='info')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def get_alert_threshold_value(self):
        """Convert threshold choice to numeric value"""
        thresholds = {'low': 30, 'medium': 60, 'high': 80}
        return thresholds.get(self.alert_threshold, 60)
    
    def get_ip_whitelist(self):
        """Parse IP whitelist into list"""
        if not self.ip_whitelist:
            return []
        return [ip.strip() for ip in self.ip_whitelist.split(',') if ip.strip()]
    
    def __str__(self):
        return f"Settings for {self.vendor.user.company}"
    
    class Meta:
        db_table = 'vendor_settings'

class Transaction(models.Model):
    STATUS_CHOICES = [
        ('safe', 'Safe'),
        ('suspicious', 'Suspicious'),
        ('fraudulent', 'Fraudulent'),
        ('blocked', 'Blocked'),
    ]
    
    vendor = models.ForeignKey(VendorProfile, on_delete=models.CASCADE)
    transaction_id = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    customer_email = models.EmailField()
    customer_ip = models.GenericIPAddressField()
    payment_method = models.CharField(max_length=50)
    billing_country = models.CharField(max_length=2, default='US')
    device_fingerprint = models.TextField(blank=True)
    
    # Fraud Detection Results
    fraud_score = models.FloatField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    risk_factors = models.TextField(blank=True)  # JSON string of risk factors
    
    # Metadata
    user_agent = models.TextField(blank=True)
    referrer = models.URLField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Transaction {self.transaction_id} - {self.status}"
    
    class Meta:
        db_table = 'transactions'
        unique_together = ['vendor', 'transaction_id']
        indexes = [
            models.Index(fields=['vendor', 'created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['fraud_score']),
        ]

class FraudAlert(models.Model):
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    ALERT_STATUS_CHOICES = [
        ('active', 'Active'),
        ('resolved', 'Resolved'),
        ('false_positive', 'False Positive'),
        ('ignored', 'Ignored'),
    ]
    
    vendor = models.ForeignKey(VendorProfile, on_delete=models.CASCADE)
    transaction = models.ForeignKey(Transaction, on_delete=models.CASCADE)
    alert_type = models.CharField(max_length=50)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    message = models.TextField()
    description = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=ALERT_STATUS_CHOICES, default='active')
    
    # Resolution tracking
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True
    )
    resolution_notes = models.TextField(blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Alert: {self.alert_type} - {self.severity}"
    
    class Meta:
        db_table = 'fraud_alerts'
        indexes = [
            models.Index(fields=['vendor', 'status']),
            models.Index(fields=['severity']),
            models.Index(fields=['created_at']),
        ]