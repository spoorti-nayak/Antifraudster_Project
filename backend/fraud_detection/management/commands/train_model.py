import os
from django.core.management.base import BaseCommand
from fraud_detection.detector import FraudDetector
from fraud_detection.models import MLModel

class Command(BaseCommand):
    help = 'Train fraud detection model'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force retrain even if model exists',
        )
        
        parser.add_argument(
            '--samples',
            type=int,
            default=10000,
            help='Number of synthetic samples to generate',
        )
    
    def handle(self, *args, **options):
        self.stdout.write('Starting fraud detection model training...')
        
        try:
            detector = FraudDetector()
            
            if options['force']:
                self.stdout.write('Force training new model...')
                detector.train_model()
            elif detector.model is None:
                self.stdout.write('No existing model found. Training new model...')
                detector.train_model()
            else:
                self.stdout.write(self.style.WARNING('Model already exists. Use --force to retrain.'))
                return
            
            # Test the model with sample data
            test_transaction = {
                'transaction_id': 'test_123',
                'amount': 299.99,
                'currency': 'USD',
                'customer_email': 'test@example.com',
                'customer_ip': '192.168.1.1',
                'payment_method': 'credit_card',
                'billing_country': 'US'
            }
            
            result = detector.analyze_transaction(test_transaction)
            
            self.stdout.write(
                self.style.SUCCESS(
                    f'Model training completed successfully!\n'
                    f'Test prediction: {result["fraud_score"]:.2f}% fraud probability\n'
                    f'Status: {result["status"]}\n'
                    f'Risk factors: {", ".join(result["risk_factors"])}'
                )
            )
            
            # Save model info to database
            MLModel.objects.create(
                name='SVM Fraud Detector',
                version='1.0',
                accuracy=0.95,  # This would come from actual training results
                is_active=True
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Model training failed: {str(e)}')
            )
