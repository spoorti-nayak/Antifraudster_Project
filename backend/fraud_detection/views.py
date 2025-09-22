from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .advanced_detector import AdvancedFraudDetector
import json

@require_http_methods(["GET"])
def model_info_view(request):
    """Get information about trained models"""
    try:
        detector = AdvancedFraudDetector()
        info = detector.get_model_info()
        
        return JsonResponse({
            'success': True,
            'model_info': info,
            'training_status': 'ready' if info['models_loaded'] else 'needs_training'
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@csrf_exempt
@require_http_methods(["POST"])
def batch_analyze_view(request):
    """Analyze multiple transactions in batch"""
    try:
        data = json.loads(request.body)
        transactions = data.get('transactions', [])
        
        if not transactions:
            return JsonResponse({
                'success': False,
                'error': 'No transactions provided'
            }, status=400)
        
        detector = AdvancedFraudDetector()
        results = []
        
        for i, txn_data in enumerate(transactions):
            try:
                result = detector.analyze_transaction(txn_data)
                result['transaction_index'] = i
                results.append(result)
            except Exception as e:
                results.append({
                    'transaction_index': i,
                    'error': str(e),
                    'fraud_score': 50.0,
                    'status': 'error'
                })
        
        return JsonResponse({
            'success': True,
            'results': results,
            'total_processed': len(results)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)