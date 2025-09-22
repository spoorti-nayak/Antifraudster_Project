import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.metrics import (
    confusion_matrix, classification_report, roc_auc_score, 
    precision_recall_curve, roc_curve, average_precision_score
)
from sklearn.model_selection import cross_val_score
import joblib
import os

class ModelEvaluator:
    """Comprehensive model evaluation and comparison"""
    
    def __init__(self, models_dir):
        self.models_dir = models_dir
        self.evaluation_results = {}
    
    def evaluate_model_performance(self, model, X_test, y_test, model_name):
        """Comprehensive evaluation of a single model"""
        try:
            # Basic predictions
            y_pred = model.predict(X_test)
            
            # Probability predictions if available
            if hasattr(model, 'predict_proba'):
                y_prob = model.predict_proba(X_test)[:, 1]
            elif hasattr(model, 'decision_function'):
                y_prob = model.decision_function(X_test)
                # Normalize to 0-1 range
                y_prob = (y_prob - y_prob.min()) / (y_prob.max() - y_prob.min())
            else:
                y_prob = y_pred.astype(float)
            
            # Calculate metrics
            metrics = {}
            
            # Basic metrics
            metrics['accuracy'] = (y_pred == y_test).mean()
            metrics['precision'] = ((y_pred == 1) & (y_test == 1)).sum() / max((y_pred == 1).sum(), 1)
            metrics['recall'] = ((y_pred == 1) & (y_test == 1)).sum() / max((y_test == 1).sum(), 1)
            metrics['f1_score'] = 2 * metrics['precision'] * metrics['recall'] / max(metrics['precision'] + metrics['recall'], 0.001)
            
            # Advanced metrics
            try:
                metrics['roc_auc'] = roc_auc_score(y_test, y_prob)
                metrics['avg_precision'] = average_precision_score(y_test, y_prob)
            except:
                metrics['roc_auc'] = 0.5
                metrics['avg_precision'] = y_test.mean()
            
            # Confusion matrix
            cm = confusion_matrix(y_test, y_pred)
            metrics['confusion_matrix'] = cm
            
            # False positive/negative rates
            tn, fp, fn, tp = cm.ravel() if cm.size == 4 else (0, 0, 0, 1)
            metrics['false_positive_rate'] = fp / max(fp + tn, 1)
            metrics['false_negative_rate'] = fn / max(fn + tp, 1)
            
            # Store detailed results
            self.evaluation_results[model_name] = {
                'metrics': metrics,
                'predictions': y_pred,
                'probabilities': y_prob,
                'true_labels': y_test
            }
            
            return metrics
            
        except Exception as e:
            print(f"Error evaluating {model_name}: {str(e)}")
            return {'error': str(e)}
    
    def compare_models(self, results_dict):
        """Compare multiple models and generate ranking"""
        comparison = []
        
        for model_name, metrics in results_dict.items():
            if 'error' not in metrics:
                comparison.append({
                    'Model': model_name,
                    'Accuracy': metrics['accuracy'],
                    'Precision': metrics['precision'],
                    'Recall': metrics['recall'],
                    'F1-Score': metrics['f1_score'],
                    'ROC-AUC': metrics.get('roc_auc', 0),
                    'Avg Precision': metrics.get('avg_precision', 0)
                })
        
        # Convert to DataFrame and sort by F1-score
        df_comparison = pd.DataFrame(comparison)
        df_comparison = df_comparison.sort_values('F1-Score', ascending=False)
        
        return df_comparison
    
    def generate_evaluation_report(self, detector, test_transactions):
        """Generate comprehensive evaluation report"""
        report = []
        report.append("FRAUD DETECTION MODEL EVALUATION REPORT")
        report.append("=" * 50)
        report.append("")
        
        # Model information
        model_info = detector.get_model_info()
        report.append(f"Models Trained: {len(model_info['models_loaded'])}")
        report.append(f"Active Models: {', '.join(model_info['models_loaded'])}")
        report.append(f"Feature Count: {len(model_info['feature_columns'])}")
        report.append("")
        
        # Test each transaction type
        report.append("SAMPLE TRANSACTION TESTING:")
        report.append("-" * 30)
        
        for txn in test_transactions:
            result = detector.analyze_transaction(txn['data'])
            report.append(f"\n{txn['name']}:")
            report.append(f"  Amount: ${txn['data']['amount']}")
            report.append(f"  Fraud Score: {result['fraud_score']:.1f}%")
            report.append(f"  Status: {result['status'].upper()}")
            report.append(f"  Risk Factors: {len(result['risk_factors'])} identified")
        
        return "\n".join(report)
