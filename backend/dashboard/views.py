from rest_framework import permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from django.db.models import Count, Q, Avg, Sum
from django.utils import timezone
from datetime import timedelta
from vendors.models import VendorProfile, Transaction, FraudAlert

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def dashboard_stats_view(request):
    """Get dashboard statistics for vendor"""
    try:
        vendor = request.user.vendorprofile
        
        # Get time range (default: last 30 days)
        days = int(request.GET.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Base querysets
        transactions = Transaction.objects.filter(
            vendor=vendor, 
            created_at__gte=start_date
        )
        
        alerts = FraudAlert.objects.filter(
            vendor=vendor,
            created_at__gte=start_date
        )
        
        # Calculate statistics
        total_transactions = transactions.count()
        
        fraud_detected = transactions.filter(
            status__in=['suspicious', 'fraudulent']
        ).count()
        
        safe_transactions = transactions.filter(status='safe').count()
        
        blocked_transactions = transactions.filter(status='blocked').count()
        
        avg_fraud_score = transactions.aggregate(
            avg_score=Avg('fraud_score')
        )['avg_score'] or 0
        
        total_amount = transactions.aggregate(
            total=Sum('amount')
        )['total'] or 0
        
        # Alert statistics
        active_alerts = alerts.filter(status='active').count()
        
        alert_by_severity = alerts.values('severity').annotate(
            count=Count('id')
        )
        
        # Transaction trends (last 7 days)
        daily_stats = []
        for i in range(7):
            day = timezone.now().date() - timedelta(days=i)
            day_start = timezone.make_aware(timezone.datetime.combine(day, timezone.datetime.min.time()))
            day_end = day_start + timedelta(days=1)
            
            day_transactions = transactions.filter(
                created_at__range=[day_start, day_end]
            )
            
            daily_stats.append({
                'date': day.isoformat(),
                'total': day_transactions.count(),
                'safe': day_transactions.filter(status='safe').count(),
                'suspicious': day_transactions.filter(status='suspicious').count(),
                'fraudulent': day_transactions.filter(status='fraudulent').count(),
                'avg_score': day_transactions.aggregate(avg=Avg('fraud_score'))['avg'] or 0
            })
        
        # Fraud rate by payment method
        fraud_by_payment = transactions.values('payment_method').annotate(
            total=Count('id'),
            fraud_count=Count('id', filter=Q(status__in=['suspicious', 'fraudulent']))
        ).order_by('-total')
        
        # Risk distribution
        risk_distribution = {
            'safe': safe_transactions,
            'suspicious': transactions.filter(status='suspicious').count(),
            'fraudulent': transactions.filter(status='fraudulent').count(),
            'blocked': blocked_transactions
        }
        
        return Response({
            'success': True,
            'stats': {
                'overview': {
                    'total_transactions': total_transactions,
                    'fraud_detected': fraud_detected,
                    'safe_transactions': safe_transactions,
                    'blocked_transactions': blocked_transactions,
                    'fraud_rate': round((fraud_detected / total_transactions * 100) if total_transactions > 0 else 0, 2),
                    'avg_fraud_score': round(avg_fraud_score, 2),
                    'total_amount': float(total_amount),
                    'active_alerts': active_alerts
                },
                'daily_trends': daily_stats[::-1],  # Reverse to show oldest first
                'fraud_by_payment': list(fraud_by_payment),
                'risk_distribution': risk_distribution,
                'alert_by_severity': {item['severity']: item['count'] for item in alert_by_severity}
            },
            'period': f"Last {days} days"
        })
    
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=404)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def realtime_stats_view(request):
    """Get real-time statistics (last hour)"""
    try:
        vendor = request.user.vendorprofile
        
        # Last hour stats
        last_hour = timezone.now() - timedelta(hours=1)
        recent_transactions = Transaction.objects.filter(
            vendor=vendor,
            created_at__gte=last_hour
        )
        
        # Last 24 hours for comparison
        last_24h = timezone.now() - timedelta(hours=24)
        daily_transactions = Transaction.objects.filter(
            vendor=vendor,
            created_at__gte=last_24h
        )
        
        recent_stats = {
            'last_hour': {
                'total': recent_transactions.count(),
                'safe': recent_transactions.filter(status='safe').count(),
                'suspicious': recent_transactions.filter(status='suspicious').count(),
                'fraudulent': recent_transactions.filter(status='fraudulent').count(),
                'avg_score': recent_transactions.aggregate(avg=Avg('fraud_score'))['avg'] or 0
            },
            'last_24h': {
                'total': daily_transactions.count(),
                'safe': daily_transactions.filter(status='safe').count(),
                'suspicious': daily_transactions.filter(status='suspicious').count(),
                'fraudulent': daily_transactions.filter(status='fraudulent').count(),
                'avg_score': daily_transactions.aggregate(avg=Avg('fraud_score'))['avg'] or 0
            }
        }
        
        # Recent alerts
        recent_alerts = FraudAlert.objects.filter(
            vendor=vendor,
            created_at__gte=last_hour,
            status='active'
        ).count()
        
        return Response({
            'success': True,
            'realtime_stats': recent_stats,
            'recent_alerts': recent_alerts,
            'timestamp': timezone.now().isoformat()
        })
    
    except VendorProfile.DoesNotExist:
        return Response({
            'success': False,
            'message': 'Vendor profile not found'
        }, status=404)