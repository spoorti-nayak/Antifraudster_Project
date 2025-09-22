from django.urls import path
from . import views

urlpatterns = [
    path('profile/', views.vendor_profile_view, name='vendor_profile'),
    path('generate-api-key/', views.generate_api_key_view, name='generate_api_key'),
    path('settings/', views.vendor_settings_view, name='vendor_settings'),
    path('transactions/', views.transactions_view, name='transactions'),
    path('fraud-alerts/', views.fraud_alerts_view, name='fraud_alerts'),
    path('fraud-alerts/<int:alert_id>/', views.update_fraud_alert_view, name='update_fraud_alert'),
]