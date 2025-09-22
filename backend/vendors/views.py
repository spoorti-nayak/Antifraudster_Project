from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
from .models import VendorProfile, VendorSettings, Transaction, FraudAlert
from .serializers import (
    VendorProfileSerializer, VendorSettingsSerializer, 
    TransactionSerializer, FraudAnalysisSerializer, FraudAlertSerializer
)
from fraud_detection.detector import FraudDetector
import json

@api_view(['GET', 'PUT'])
@permission_classes([permissions.IsAuthenticated])
def vendor_profile_view(request):
    """Get or update vendor profile"""
    try:
        vendor = request.user.vendorprofile
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'GET':
        serializer = VendorProfileSerializer(vendor)
        return Response({
            'success': True,
            'vendor': serializer.data
        })
    
    elif request.method == 'PUT':
        serializer = VendorProfileSerializer(vendor, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            
            # Update integration status if website URL is provided
            if 'website_url' in request.data and request.data['website_url']:
                vendor.integration_status = 'connected'
                vendor.save()
            
            return Response({
                'success': True,
                'message': 'Profile updated successfully',
                'vendor': serializer.data
            })
        
        return Response({
            'success': False,
            'message': 'Update failed',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def generate_api_key_view(request):
    """Generate new API key for vendor"""
    try:
        vendor = request.user.vendorprofile
        new_api_key = vendor.regenerate_api_key()
        
        return Response({
            'success': True,
            'message': 'New API key generated successfully',
            'api_key': new_api_key,
            'created_at': vendor.updated_at.isoformat()
        })
    
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET', 'PUT'])
@permission_classes([permissions.IsAuthenticated])
def vendor_settings_view(request):
    """Get or update vendor settings"""
    try:
        vendor = request.user.vendorprofile
        settings, created = VendorSettings.objects.get_or_create(vendor=vendor)
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'GET':
        serializer = VendorSettingsSerializer(settings)
        return Response({
            'success': True,
            'settings': serializer.data
        })
    
    elif request.method == 'PUT':
        serializer = VendorSettingsSerializer(settings, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response({
                'success': True,
                'message': 'Settings updated successfully',
                'settings': serializer.data
            })
        
        return Response({
            'success': False,
            'message': 'Update failed',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def transactions_view(request):
    """Get vendor's transactions with filtering"""
    try:
        vendor = request.user.vendorprofile
        transactions = Transaction.objects.filter(vendor=vendor).order_by('-created_at')
        
        # Apply filters
        status_filter = request.GET.get('status')
        if status_filter:
            transactions = transactions.filter(status=status_filter)
        
        days = request.GET.get('days', 30)
        try:
            days = int(days)
            from datetime import timedelta
            start_date = timezone.now() - timedelta(days=days)
            transactions = transactions.filter(created_at__gte=start_date)
        except ValueError:
            pass
        
        # Pagination
        page_size = int(request.GET.get('page_size', 20))
        page = int(request.GET.get('page', 1))
        start = (page - 1) * page_size
        end = start + page_size
        
        total_count = transactions.count()
        transactions_page = transactions[start:end]
        
        serializer = TransactionSerializer(transactions_page, many=True)
        
        return Response({
            'success': True,
            'transactions': serializer.data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total_count': total_count,
                'total_pages': (total_count + page_size - 1) // page_size
            }
        })
    
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=status.HTTP_404_NOT_FOUND)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def fraud_alerts_view(request):
    """Get vendor's fraud alerts"""
    try:
        vendor = request.user.vendorprofile
        alerts = FraudAlert.objects.filter(vendor=vendor).order_by('-created_at')
        
        # Apply filters
        status_filter = request.GET.get('status')
        if status_filter:
            alerts = alerts.filter(status=status_filter)
        
        severity_filter = request.GET.get('severity')
        if severity_filter:
            alerts = alerts.filter(severity=severity_filter)
        
        serializer = FraudAlertSerializer(alerts, many=True)
        
        return Response({
            'success': True,
            'alerts': serializer.data
        })
    
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=status.HTTP_404_NOT_FOUND)

@api_view(['PUT'])
@permission_classes([permissions.IsAuthenticated])
def update_fraud_alert_view(request, alert_id):
    """Update fraud alert status"""
    try:
        vendor = request.user.vendorprofile
        alert = get_object_or_404(FraudAlert, id=alert_id, vendor=vendor)
        
        # Update status and resolution info
        alert.status = request.data.get('status', alert.status)
        alert.resolution_notes = request.data.get('resolution_notes', alert.resolution_notes)
        
        if alert.status in ['resolved', 'false_positive', 'ignored']:
            alert.resolved_by = request.user
            alert.resolved_at = timezone.now()
        
        alert.save()
        
        serializer = FraudAlertSerializer(alert)
        
        return Response({
            'success': True,
            'message': 'Alert updated successfully',
            'alert': serializer.data
        })
    
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=status.HTTP_404_NOT_FOUND)

# API Key Authentication for external vendor calls
from rest_framework.authentication import BaseAuthentication
from rest_framework.exceptions import AuthenticationFailed

class APIKeyAuthentication(BaseAuthentication):
    def authenticate(self, request):
        api_key = request.headers.get('X-API-Key')
        if not api_key or not api_key.startswith('vs_'):
            return None
        
        try:
            vendor = VendorProfile.objects.get(api_key=api_key)
            if vendor.user.status != 'active':
                raise AuthenticationFailed('Account suspended')
            return (vendor.user, vendor)
        except VendorProfile.DoesNotExist:
            raise AuthenticationFailed('Invalid API key')

@api_view(['POST'])
@permission_classes([permissions.AllowAny])  # Uses APIKeyAuthentication
def analyze_fraud_view(request):
    """Analyze transaction for fraud (called by vendor's website)"""
    # Authenticate using API key
    auth = APIKeyAuthentication()
    try:
        user, vendor = auth.authenticate(request)
    except (AuthenticationFailed, TypeError):
        return Response({
            'success': False,
            'message': 'Invalid API key'
        }, status=status.HTTP_401_UNAUTHORIZED)
    
    # Validate request data
    serializer = FraudAnalysisSerializer(data=request.data)
    if not serializer.is_valid():
        return Response({
            'success': False,
            'message': 'Invalid data',
            'errors': serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        with transaction.atomic():
            # Update API usage stats
            vendor.api_requests_today += 1
            vendor.total_requests += 1
            vendor.last_api_call = timezone.now()
            vendor.save()
            
            # Run fraud analysis
            detector = FraudDetector()
            analysis_result = detector.analyze_transaction(serializer.validated_data)
            
            # Save transaction
            transaction_data = serializer.validated_data.copy()
            transaction_data.update({
                'vendor': vendor,
                'fraud_score': analysis_result['fraud_score'],
                'status': analysis_result['status'],
                'risk_factors': json.dumps(analysis_result.get('risk_factors', []))
            })
            
            transaction_obj = Transaction.objects.create(**transaction_data)
            
            # Create fraud alert if necessary
            if analysis_result['status'] in ['suspicious', 'fraudulent']:
                severity = 'high' if analysis_result['status'] == 'fraudulent' else 'medium'
                alert_message = f"Fraud detected: {analysis_result['status'].title()}"
                
                FraudAlert.objects.create(
                    vendor=vendor,
                    transaction=transaction_obj,
                    alert_type='fraud_detection',
                    severity=severity,
                    message=alert_message,
                    description=json.dumps(analysis_result.get('risk_factors', []))
                )
            
            return Response({
                'success': True,
                'transaction_id': transaction_obj.transaction_id,
                'fraud_score': analysis_result['fraud_score'],
                'status': analysis_result['status'],
                'risk_factors': analysis_result.get('risk_factors', []),
                'recommendation': analysis_result.get('recommendation', 'Process normally')
            })
    
    except Exception as e:
        return Response({
            'success': False,
            'message': 'Analysis failed',
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)