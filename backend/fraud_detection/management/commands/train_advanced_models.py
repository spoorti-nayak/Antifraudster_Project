import os
import pandas as pd
from django.core.management.base import BaseCommand
from django.conf import settings
from fraud_detection.advanced_detector import AdvancedFraudDetector
from fraud_detection.models import MLModel

class Command(BaseCommand):
    help = 'Train advanced fraud detection models with multiple algorithms'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dataset',
            type=str,
            help='Path to CSV dataset file',
        )
        
        parser.add_argument(
            '--samples',
            type=int,
            default=50000,
            help='Number of synthetic samples to generate if no dataset provided',
        )
        
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force retrain even if models exist',
        )
        
        parser.add_argument(
            '--models',
            nargs='+',
            choices=['random_forest', 'svm_rbf', 'logistic_regression', 'neural_network', 'isolation_forest'],
            help='Specific models to train (default: all)',
        )
        
        parser.add_argument(
            '--test-mode',
            action='store_true',
            help='Run in test mode with smaller dataset',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting Advanced Fraud Detection Training...'))
        
        try:
            detector = AdvancedFraudDetector()
            
            # Load dataset or generate synthetic data
            if options['dataset'] and os.path.exists(options['dataset']):
                self.stdout.write(f'Loading dataset from: {options["dataset"]}')
                df = pd.read_csv(options['dataset'])
                self.stdout.write(f'Dataset loaded: {df.shape[0]} rows, {df.shape[1]} columns')
                
                # Validate required columns
                required_cols = ['is_fraud']
                missing_cols = [col for col in required_cols if col not in df.columns]
                if missing_cols:
                    self.stdout.write(
                        self.style.ERROR(f'Missing required columns: {missing_cols}')
                    )
                    return
                    
            else:
                sample_size = 10000 if options['test_mode'] else options['samples']
                self.stdout.write(f'Generating synthetic dataset with {sample_size} samples...')
                df = detector.generate_realistic_dataset(sample_size)
            
            # Display dataset statistics
            fraud_rate = df['is_fraud'].mean()
            self.stdout.write(f'Dataset statistics:')
            self.stdout.write(f'  Total transactions: {len(df):,}')
            self.stdout.write(f'  Fraudulent: {df["is_fraud"].sum():,} ({fraud_rate:.2%})')
            self.stdout.write(f'  Legitimate: {(~df["is_fraud"].astype(bool)).sum():,} ({1-fraud_rate:.2%})')
            
            # Filter models if specified
            if options['models']:
                original_configs = detector.model_configs.copy()
                detector.model_configs = {
                    name: config for name, config in original_configs.items()
                    if name in options['models']
                }
                self.stdout.write(f'Training only specified models: {list(detector.model_configs.keys())}')
            
            # Train models
            self.stdout.write('\n' + '='*60)
            self.stdout.write('STARTING MODEL TRAINING')
            self.stdout.write('='*60)
            
            performances = detector.train_models(df)
            
            # Save model records to database
            self.save_model_records(performances)
            
            # Test with sample transactions
            self.test_trained_models(detector)
            
            self.stdout.write('\n' + '='*60)
            self.stdout.write('TRAINING COMPLETED SUCCESSFULLY')
            self.stdout.write('='*60)
            
            # Display final summary
            self.display_final_summary(performances, detector)
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'Training failed: {str(e)}')
            )
            import traceback
            self.stdout.write(traceback.format_exc())
    
    def save_model_records(self, performances):
        """Save model performance records to database"""
        try:
            for model_name, perf in performances.items():
                # Deactivate old models
                MLModel.objects.filter(name=model_name, is_active=True).update(is_active=False)
                
                # Create new model record
                MLModel.objects.create(
                    name=model_name,
                    version='2.0',
                    accuracy=perf['test_accuracy'],
                    is_active=True
                )
            
            self.stdout.write(
                self.style.SUCCESS(f'Saved {len(performances)} model records to database')
            )
        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f'Failed to save model records: {str(e)}')
            )
    
    def test_trained_models(self, detector):
        """Test trained models with sample transactions"""
        self.stdout.write('\n' + '-'*40)
        self.stdout.write('TESTING TRAINED MODELS')
        self.stdout.write('-'*40)
        
        test_transactions = [
            {
                'name': 'Normal Transaction',
                'data': {
                    'transaction_id': 'test_001',
                    'amount': 89.99,
                    'currency': 'USD',
                    'customer_email': 'john@gmail.com',
                    'customer_ip': '192.168.1.1',
                    'payment_method': 'credit_card',
                    'billing_country': 'US'
                }
            },
            {
                'name': 'Suspicious Transaction',
                'data': {
                    'transaction_id': 'test_002',
                    'amount': 2500.00,
                    'currency': 'USD',
                    'customer_email': 'user@tempmail.com',
                    'customer_ip': '10.0.0.1',
                    'payment_method': 'credit_card',
                    'billing_country': 'NG'
                }
            },
            {
                'name': 'High-Risk Transaction',
                'data': {
                    'transaction_id': 'test_003',
                    'amount': 5000.00,
                    'currency': 'USD',
                    'customer_email': 'fake@disposable.email',
                    'customer_ip': '1.2.3.4',
                    'payment_method': 'crypto',
                    'billing_country': 'XX'
                }
            }
        ]
        
        for test in test_transactions:
            self.stdout.write(f'\nTesting: {test["name"]}')
            result = detector.analyze_transaction(test['data'])
            
            self.stdout.write(f'  Fraud Score: {result["fraud_score"]:.1f}%')
            self.stdout.write(f'  Status: {result["status"].upper()}')
            self.stdout.write(f'  Recommendation: {result["recommendation"]}')
            self.stdout.write(f'  Risk Factors: {", ".join(result["risk_factors"][:3])}')
            if len(result["risk_factors"]) > 3:
                self.stdout.write(f'    ... and {len(result["risk_factors"])-3} more factors')
    
    def display_final_summary(self, performances, detector):
        """Display final training summary"""
        self.stdout.write('\nMODEL PERFORMANCE SUMMARY:')
        self.stdout.write('-' * 60)
        
        # Performance table
        self.stdout.write(f'{"Model":<20} {"Accuracy":<10} {"Precision":<10} {"Recall":<10} {"F1-Score":<10}')
        self.stdout.write('-' * 60)
        
        for model_name, perf in performances.items():
            self.stdout.write(
                f'{model_name:<20} '
                f'{perf["test_accuracy"]:<10.3f} '
                f'{perf["precision"]:<10.3f} '
                f'{perf["recall"]:<10.3f} '
                f'{perf["f1_score"]:<10.3f}'
            )
        
        # Best performing model
        best_model = max(performances.items(), key=lambda x: x[1]['f1_score'])
        self.stdout.write(f'\nBest Performing Model: {best_model[0]} (F1: {best_model[1]["f1_score"]:.3f})')
        
        # Ensemble weights
        self.stdout.write(f'\nEnsemble Weights:')
        for model, weight in detector.ensemble_weights.items():
            self.stdout.write(f'  {model}: {weight:.3f}')
        
        # Model files location
        self.stdout.write(f'\nModel files saved in: {detector.models_dir}')
        
        # Feature importance (if available)
        if detector.feature_importance:
            self.stdout.write('\nTop Important Features (Random Forest):')
            rf_importance = detector.feature_importance.get('random_forest', {})
            if rf_importance:
                sorted_features = sorted(rf_importance.items(), key=lambda x: x[1], reverse=True)
                for feat, imp in sorted_features[:10]:
                    self.stdout.write(f'  {feat}: {imp:.3f}')
        
        self.stdout.write('\nREADY FOR PRODUCTION USE!')
        self.stdout.write('The fraud detection system is now trained and ready to analyze transactions.')