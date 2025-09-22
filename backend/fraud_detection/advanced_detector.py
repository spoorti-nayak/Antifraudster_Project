# fraud_detection/advanced_detector.py
import os
import json
import pickle
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder, RobustScaler
from sklearn.model_selection import train_test_split, GridSearchCV, cross_val_score
from sklearn.metrics import classification_report, accuracy_score, precision_recall_fscore_support, confusion_matrix
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from imblearn.over_sampling import SMOTE
from imblearn.under_sampling import RandomUnderSampler
from imblearn.pipeline import Pipeline as ImbPipeline
import warnings
warnings.filterwarnings('ignore')

from django.conf import settings
import joblib
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class AdvancedFraudDetector:
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.label_encoders = {}
        self.feature_columns = []
        self.models_dir = getattr(settings, 'ML_MODELS_DIR', 'ml_models')
        self.ensemble_weights = {}
        self.feature_importance = {}
        
        if not os.path.exists(self.models_dir):
            os.makedirs(self.models_dir)
        
        # Initialize multiple model architectures
        self.model_configs = {
            'random_forest': {
                'model': RandomForestClassifier(
                    n_estimators=200,
                    max_depth=15,
                    min_samples_split=5,
                    min_samples_leaf=2,
                    random_state=42,
                    n_jobs=-1
                ),
                'name': 'Random Forest'
            },
            'svm_rbf': {
                'model': SVC(
                    kernel='rbf',
                    C=10.0,
                    gamma='scale',
                    probability=True,
                    random_state=42
                ),
                'name': 'SVM RBF'
            },
            'logistic_regression': {
                'model': LogisticRegression(
                    C=1.0,
                    penalty='l2',
                    solver='liblinear',
                    random_state=42,
                    max_iter=1000
                ),
                'name': 'Logistic Regression'
            },
            'neural_network': {
                'model': MLPClassifier(
                    hidden_layer_sizes=(100, 50, 25),
                    activation='relu',
                    solver='adam',
                    alpha=0.001,
                    random_state=42,
                    max_iter=1000,
                    early_stopping=True,
                    validation_fraction=0.1
                ),
                'name': 'Neural Network'
            },
            'isolation_forest': {
                'model': IsolationForest(
                    contamination=0.1,
                    random_state=42,
                    n_jobs=-1
                ),
                'name': 'Isolation Forest',
                'unsupervised': True
            }
        }
        
        self.load_models()
    
    def generate_realistic_dataset(self, n_samples=50000):
        """Generate more realistic fraud detection dataset"""
        np.random.seed(42)
        
        data = []
        
        # Create realistic patterns for legitimate and fraudulent transactions
        for i in range(n_samples):
            # Time-based features
            hour = np.random.randint(0, 24)
            day_of_week = np.random.randint(0, 7)
            
            # Determine if this will be fraud (20% fraud rate)
            is_fraud = np.random.random() < 0.20
            
            if not is_fraud:
                # Legitimate transaction patterns
                amount = np.random.lognormal(mean=3.5, sigma=1.2)  # Typical purchase amounts
                amount = min(amount, 5000)  # Cap reasonable amounts
                
                # Normal business hours more likely
                hour_prob = np.random.choice(
                    list(range(24)), 
                    p=self._get_normal_hour_distribution()
                )
                
                # Geographic consistency
                country_risk = np.random.choice(
                    ['low', 'medium', 'high'], 
                    p=[0.7, 0.25, 0.05]
                )
                
                # Trusted payment methods
                payment_method = np.random.choice(
                    ['credit_card', 'debit_card', 'paypal', 'bank_transfer'],
                    p=[0.4, 0.3, 0.2, 0.1]
                )
                
                # Email domain patterns
                email_domain_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.8, 0.15, 0.05]
                )
                
                # IP consistency
                ip_country_match = np.random.choice([True, False], p=[0.85, 0.15])
                
                # Velocity patterns (normal spending)
                velocity_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.7, 0.25, 0.05]
                )
                
                # Device consistency
                device_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.8, 0.15, 0.05]
                )
                
                # Account age (older accounts less risky)
                account_age_days = np.random.exponential(365) + 30
                account_age_days = min(account_age_days, 3650)  # Cap at 10 years
                
                # Transaction frequency
                transactions_last_24h = np.random.poisson(2)  # Average 2 per day
                transactions_last_7d = np.random.poisson(14)   # Average 2 per day * 7
                
            else:
                # Fraudulent transaction patterns
                amount = np.random.lognormal(mean=4.5, sigma=1.8)  # Higher amounts
                amount = min(amount, 15000)  # Higher fraud caps
                
                # Unusual hours more common
                hour_prob = np.random.choice(
                    list(range(24)),
                    p=self._get_fraud_hour_distribution()
                )
                
                # Higher risk countries
                country_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.2, 0.3, 0.5]
                )
                
                # Varied payment methods
                payment_method = np.random.choice(
                    ['credit_card', 'debit_card', 'paypal', 'bank_transfer', 'crypto'],
                    p=[0.5, 0.2, 0.15, 0.1, 0.05]
                )
                
                # Suspicious email domains
                email_domain_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.3, 0.4, 0.3]
                )
                
                # Geographic mismatches common
                ip_country_match = np.random.choice([True, False], p=[0.4, 0.6])
                
                # High velocity patterns
                velocity_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.2, 0.3, 0.5]
                )
                
                # Suspicious devices
                device_risk = np.random.choice(
                    ['low', 'medium', 'high'],
                    p=[0.3, 0.4, 0.3]
                )
                
                # New accounts more risky
                account_age_days = np.random.exponential(90) + 1
                account_age_days = min(account_age_days, 1000)
                
                # Burst patterns
                transactions_last_24h = np.random.poisson(8)  # Higher frequency
                transactions_last_7d = np.random.poisson(25)
            
            # Additional derived features
            amount_log = np.log1p(amount)
            is_weekend = 1 if day_of_week >= 5 else 0
            is_night = 1 if hour < 6 or hour > 22 else 0
            velocity_ratio = transactions_last_24h / max(transactions_last_7d, 1)
            
            data.append({
                'transaction_id': f'txn_{i:06d}',
                'amount': round(amount, 2),
                'amount_log': round(amount_log, 4),
                'hour': hour_prob if not is_fraud else hour,
                'day_of_week': day_of_week,
                'is_weekend': is_weekend,
                'is_night': is_night,
                'country_risk': country_risk,
                'payment_method': payment_method,
                'email_domain_risk': email_domain_risk,
                'ip_country_match': int(ip_country_match),
                'velocity_risk': velocity_risk,
                'device_risk': device_risk,
                'account_age_days': round(account_age_days, 0),
                'transactions_last_24h': transactions_last_24h,
                'transactions_last_7d': transactions_last_7d,
                'velocity_ratio': round(velocity_ratio, 4),
                'is_fraud': int(is_fraud)
            })
        
        return pd.DataFrame(data)
    
    def _get_normal_hour_distribution(self):
        """Normal transaction hour distribution - higher during business hours"""
        probs = np.array([0.02, 0.01, 0.01, 0.01, 0.01, 0.02,  # 0-5 AM
                         0.03, 0.04, 0.06, 0.08, 0.09, 0.10,    # 6-11 AM  
                         0.09, 0.08, 0.07, 0.06, 0.05, 0.05,    # 12-17 PM
                         0.04, 0.04, 0.03, 0.03, 0.02, 0.02])   # 18-23 PM
        return probs / probs.sum()
    
    def _get_fraud_hour_distribution(self):
        """Fraud transaction hour distribution - more evenly distributed"""
        probs = np.array([0.05, 0.04, 0.04, 0.03, 0.03, 0.03,  # 0-5 AM
                         0.04, 0.05, 0.06, 0.05, 0.05, 0.06,    # 6-11 AM
                         0.05, 0.05, 0.05, 0.04, 0.04, 0.04,    # 12-17 PM
                         0.04, 0.05, 0.06, 0.06, 0.05, 0.05])   # 18-23 PM
        return probs / probs.sum()
    
    def prepare_features(self, df):
        """Prepare and engineer features for training"""
        # Categorical columns
        categorical_columns = ['country_risk', 'payment_method', 'email_domain_risk', 'velocity_risk', 'device_risk']
        
        # Numerical columns
        numerical_columns = [
            'amount', 'amount_log', 'hour', 'day_of_week', 'account_age_days',
            'transactions_last_24h', 'transactions_last_7d', 'velocity_ratio'
        ]
        
        # Boolean columns (already encoded as 0/1)
        boolean_columns = ['ip_country_match', 'is_weekend', 'is_night']
        
        # Encode categorical variables
        for col in categorical_columns:
            if col not in self.label_encoders:
                self.label_encoders[col] = LabelEncoder()
                df[col] = self.label_encoders[col].fit_transform(df[col])
            else:
                df[col] = self.label_encoders[col].transform(df[col])
        
        # Store feature columns
        self.feature_columns = numerical_columns + categorical_columns + boolean_columns
        
        return df[self.feature_columns]
    
    def train_models(self, df=None):
        """Train multiple fraud detection models"""
        if df is None:
            print("Generating realistic fraud detection dataset...")
            df = self.generate_realistic_dataset(50000)
        
        print(f"Dataset shape: {df.shape}")
        print(f"Fraud rate: {df['is_fraud'].mean():.3f}")
        
        # Prepare features
        X = self.prepare_features(df.copy())
        y = df['is_fraud']
        
        print(f"Feature columns: {self.feature_columns}")
        print(f"Features shape: {X.shape}")
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"Training set shape: {X_train.shape}")
        print(f"Test set shape: {X_test.shape}")
        
        # Scale features
        self.scalers['standard'] = StandardScaler()
        X_train_scaled = self.scalers['standard'].fit_transform(X_train)
        X_test_scaled = self.scalers['standard'].transform(X_test)
        
        # Train each model
        model_performances = {}
        
        for model_name, config in self.model_configs.items():
            print(f"\n--- Training {config['name']} ---")
            
            try:
                if config.get('unsupervised'):
                    # Unsupervised anomaly detection
                    model = config['model']
                    model.fit(X_train_scaled[y_train == 0])  # Train only on normal data
                    
                    # Predict anomalies
                    y_pred_train = model.predict(X_train_scaled)
                    y_pred_test = model.predict(X_test_scaled)
                    
                    # Convert to binary (1 for normal, -1 for anomaly)
                    y_pred_train = (y_pred_train == -1).astype(int)
                    y_pred_test = (y_pred_test == -1).astype(int)
                    
                else:
                    # Supervised learning with SMOTE for imbalance
                    smote = SMOTE(random_state=42)
                    X_train_balanced, y_train_balanced = smote.fit_resample(X_train_scaled, y_train)
                    
                    print(f"Original training set: {X_train_scaled.shape}")
                    print(f"Balanced training set: {X_train_balanced.shape}")
                    print(f"Original fraud rate: {y_train.mean():.3f}")
                    print(f"Balanced fraud rate: {y_train_balanced.mean():.3f}")
                    
                    # Train model
                    model = config['model']
                    model.fit(X_train_balanced, y_train_balanced)
                    
                    # Predictions
                    y_pred_train = model.predict(X_train_scaled)
                    y_pred_test = model.predict(X_test_scaled)
                
                # Store model
                self.models[model_name] = model
                
                # Evaluate performance
                train_accuracy = accuracy_score(y_train, y_pred_train)
                test_accuracy = accuracy_score(y_test, y_pred_test)
                
                # Detailed metrics
                precision, recall, f1, support = precision_recall_fscore_support(
                    y_test, y_pred_test, average='weighted'
                )
                
                model_performances[model_name] = {
                    'train_accuracy': train_accuracy,
                    'test_accuracy': test_accuracy,
                    'precision': precision,
                    'recall': recall,
                    'f1_score': f1
                }
                
                print(f"Training Accuracy: {train_accuracy:.4f}")
                print(f"Test Accuracy: {test_accuracy:.4f}")
                print(f"Precision: {precision:.4f}")
                print(f"Recall: {recall:.4f}")
                print(f"F1 Score: {f1:.4f}")
                
                # Classification report
                print("\nDetailed Classification Report:")
                print(classification_report(y_test, y_pred_test))
                
                # Feature importance (if available)
                if hasattr(model, 'feature_importances_'):
                    importance = model.feature_importances_
                    self.feature_importance[model_name] = dict(zip(self.feature_columns, importance))
                    
                    print("\nTop 10 Important Features:")
                    feature_imp = sorted(zip(self.feature_columns, importance), 
                                       key=lambda x: x[1], reverse=True)
                    for feat, imp in feature_imp[:10]:
                        print(f"  {feat}: {imp:.4f}")
                
            except Exception as e:
                print(f"Error training {model_name}: {str(e)}")
                continue
        
        # Calculate ensemble weights based on performance
        self._calculate_ensemble_weights(model_performances)
        
        # Save all models
        self.save_models()
        
        print(f"\n--- Training Summary ---")
        print("Model Performance Comparison:")
        for model_name, perf in model_performances.items():
            print(f"{model_name:20}: Acc={perf['test_accuracy']:.4f}, F1={perf['f1_score']:.4f}")
        
        return model_performances
    
    def _calculate_ensemble_weights(self, performances):
        """Calculate weights for ensemble prediction based on F1 scores"""
        f1_scores = {name: perf['f1_score'] for name, perf in performances.items()}
        total_f1 = sum(f1_scores.values())
        
        if total_f1 > 0:
            self.ensemble_weights = {
                name: score / total_f1 for name, score in f1_scores.items()
            }
        else:
            # Equal weights if all models failed
            num_models = len(performances)
            self.ensemble_weights = {
                name: 1.0 / num_models for name in performances.keys()
            }
    
    def predict_ensemble(self, X):
        """Make ensemble prediction using weighted average"""
        if not self.models:
            raise ValueError("No trained models available")
        
        # Scale features
        X_scaled = self.scalers['standard'].transform(X)
        
        predictions = {}
        probabilities = {}
        
        for model_name, model in self.models.items():
            try:
                if self.model_configs[model_name].get('unsupervised'):
                    # Anomaly detection
                    pred = model.predict(X_scaled)
                    prob = model.decision_function(X_scaled)
                    # Convert to probability-like scores
                    prob = 1 / (1 + np.exp(-prob))  # Sigmoid transformation
                    pred = (pred == -1).astype(int)
                else:
                    # Supervised prediction
                    pred = model.predict(X_scaled)
                    if hasattr(model, 'predict_proba'):
                        prob = model.predict_proba(X_scaled)[:, 1]
                    else:
                        prob = pred.astype(float)
                
                predictions[model_name] = pred
                probabilities[model_name] = prob
                
            except Exception as e:
                logger.warning(f"Prediction failed for {model_name}: {str(e)}")
                continue
        
        if not predictions:
            raise ValueError("All model predictions failed")
        
        # Weighted ensemble prediction
        ensemble_prob = np.zeros(len(X))
        total_weight = 0
        
        for model_name, prob in probabilities.items():
            weight = self.ensemble_weights.get(model_name, 1.0)
            ensemble_prob += weight * prob
            total_weight += weight
        
        if total_weight > 0:
            ensemble_prob /= total_weight
        
        return ensemble_prob
    
    def analyze_transaction(self, transaction_data):
        """Analyze transaction using ensemble of models"""
        try:
            if not self.models:
                raise Exception("No trained models available")
            
            # Extract and prepare features
            features = self.extract_features(transaction_data)
            
            # Create feature vector
            feature_vector = []
            for col in self.feature_columns:
                if col in ['country_risk', 'payment_method', 'email_domain_risk', 'velocity_risk', 'device_risk']:
                    if col in self.label_encoders:
                        try:
                            encoded_value = self.label_encoders[col].transform([features[col]])[0]
                        except ValueError:
                            encoded_value = 0
                    else:
                        encoded_value = 0
                    feature_vector.append(encoded_value)
                else:
                    feature_vector.append(features.get(col, 0))
            
            # Make prediction
            feature_array = np.array(feature_vector).reshape(1, -1)
            fraud_probability = self.predict_ensemble(feature_array)[0]
            fraud_score = fraud_probability * 100
            
            # Determine status and recommendation
            if fraud_score >= 85:
                status = 'fraudulent'
                recommendation = 'Block transaction immediately'
            elif fraud_score >= 65:
                status = 'suspicious'
                recommendation = 'Require additional verification'
            else:
                status = 'safe'
                recommendation = 'Process normally'
            
            # Generate detailed risk factors
            risk_factors = self.generate_detailed_risk_factors(features, fraud_score)
            
            return {
                'fraud_score': round(fraud_score, 2),
                'status': status,
                'recommendation': recommendation,
                'risk_factors': risk_factors,
                'model_ensemble': list(self.models.keys()),
                'feature_analysis': self._get_feature_analysis(features)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing transaction: {str(e)}")
            return {
                'fraud_score': 50.0,
                'status': 'suspicious',
                'recommendation': 'Manual review required - Analysis error',
                'risk_factors': [f'Analysis error: {str(e)}'],
                'error': str(e)
            }
    
    def extract_features(self, transaction_data):
        """Extract comprehensive features from transaction data"""
        try:
            # Basic transaction features
            amount = float(transaction_data.get('amount', 0))
            amount_log = np.log1p(amount)
            
            # Time features
            current_time = datetime.now()
            hour = current_time.hour
            day_of_week = current_time.weekday()
            is_weekend = 1 if day_of_week >= 5 else 0
            is_night = 1 if hour < 6 or hour > 22 else 0
            
            # Risk assessments
            country_risk = self.assess_country_risk(transaction_data.get('billing_country', 'US'))
            email_domain_risk = self.assess_email_domain_risk(transaction_data.get('customer_email', ''))
            ip_country_match = int(self.assess_ip_country_match(
                transaction_data.get('customer_ip', ''),
                transaction_data.get('billing_country', 'US')
            ))
            velocity_risk = self.assess_velocity_risk(transaction_data)
            device_risk = self.assess_device_risk(transaction_data.get('device_fingerprint', ''))
            
            # Account and velocity features (simplified for demo)
            account_age_days = 365  # Default to 1 year old account
            transactions_last_24h = np.random.poisson(2)  # Could be calculated from actual data
            transactions_last_7d = np.random.poisson(14)
            velocity_ratio = transactions_last_24h / max(transactions_last_7d, 1)
            
            return {
                'amount': amount,
                'amount_log': amount_log,
                'hour': hour,
                'day_of_week': day_of_week,
                'is_weekend': is_weekend,
                'is_night': is_night,
                'country_risk': country_risk,
                'payment_method': transaction_data.get('payment_method', 'credit_card'),
                'email_domain_risk': email_domain_risk,
                'ip_country_match': ip_country_match,
                'velocity_risk': velocity_risk,
                'device_risk': device_risk,
                'account_age_days': account_age_days,
                'transactions_last_24h': transactions_last_24h,
                'transactions_last_7d': transactions_last_7d,
                'velocity_ratio': velocity_ratio
            }
            
        except Exception as e:
            logger.error(f"Feature extraction error: {str(e)}")
            # Return safe default features
            return {
                'amount': float(transaction_data.get('amount', 0)),
                'amount_log': np.log1p(float(transaction_data.get('amount', 0))),
                'hour': 12, 'day_of_week': 2, 'is_weekend': 0, 'is_night': 0,
                'country_risk': 'low', 'payment_method': 'credit_card',
                'email_domain_risk': 'low', 'ip_country_match': 1,
                'velocity_risk': 'low', 'device_risk': 'low',
                'account_age_days': 365, 'transactions_last_24h': 2,
                'transactions_last_7d': 14, 'velocity_ratio': 0.14
            }
    
    def assess_country_risk(self, country_code):
        """Enhanced country risk assessment"""
        high_risk = ['NG', 'PK', 'BD', 'GH', 'KE', 'UA', 'RO', 'BG']
        medium_risk = ['CN', 'RU', 'BR', 'IN', 'MX', 'TR', 'ID', 'TH', 'VN']
        
        if country_code in high_risk:
            return 'high'
        elif country_code in medium_risk:
            return 'medium'
        else:
            return 'low'
    
    def assess_email_domain_risk(self, email):
        """Enhanced email domain risk assessment"""
        if not email or '@' not in email:
            return 'high'
        
        domain = email.split('@')[1].lower()
        
        trusted_domains = [
            'gmail.com', 'yahoo.com', 'outlook.com', 'hotmail.com', 'aol.com',
            'icloud.com', 'live.com', 'msn.com', 'comcast.net', 'verizon.net'
        ]
        
        suspicious_patterns = [
            'temp', 'disposable', '10minute', 'guerilla', 'mailinator',
            'throwaway', 'fake', 'spam', 'trash'
        ]
        
        if domain in trusted_domains:
            return 'low'
        elif any(pattern in domain for pattern in suspicious_patterns):
            return 'high'
        elif len(domain.split('.')[0]) < 4:  # Very short domain names
            return 'high'
        else:
            return 'medium'
    
    def assess_ip_country_match(self, ip_address, billing_country):
        """Assess if IP geolocation matches billing country"""
        # In production, use a real IP geolocation service
        # For demo, simulate realistic mismatch rates
        return np.random.choice([True, False], p=[0.8, 0.2])
    
    def assess_velocity_risk(self, transaction_data):
        """Assess transaction velocity risk based on amount and patterns"""
        amount = float(transaction_data.get('amount', 0))
        
        if amount > 2000:
            return 'high'
        elif amount > 500:
            return 'medium'
        else:
            return 'low'
    
    def assess_device_risk(self, device_fingerprint):
        """Assess device risk based on fingerprint characteristics"""
        if not device_fingerprint:
            return 'medium'
        elif len(device_fingerprint) < 20:
            return 'high'
        elif 'bot' in device_fingerprint.lower() or 'crawler' in device_fingerprint.lower():
            return 'high'
        else:
            return 'low'
    
    def generate_detailed_risk_factors(self, features, fraud_score):
        """Generate comprehensive risk factor explanations"""
        risk_factors = []
        
        # Amount-based analysis
        amount = features['amount']
        if amount > 2000:
            risk_factors.append(f"High transaction amount: ${amount:.2f}")
        elif amount < 1:
            risk_factors.append(f"Unusually low amount: ${amount:.2f}")
        elif amount > 1000:
            risk_factors.append(f"Large transaction amount: ${amount:.2f}")
        
        # Time-based analysis
        if features['is_night']:
            risk_factors.append(f"Transaction during unusual hours: {features['hour']}:00")
        if features['is_weekend']:
            risk_factors.append("Weekend transaction pattern")
        
        # Geographic analysis
        if features['country_risk'] == 'high':
            risk_factors.append("High-risk country detected")
        elif features['country_risk'] == 'medium':
            risk_factors.append("Medium-risk country detected")
        
        if not features['ip_country_match']:
            risk_factors.append("IP location doesn't match billing country")
        
        # Email and device analysis
        if features['email_domain_risk'] == 'high':
            risk_factors.append("Suspicious email domain detected")
        elif features['email_domain_risk'] == 'medium':
            risk_factors.append("Uncommon email domain")
        
        if features['device_risk'] == 'high':
            risk_factors.append("Suspicious device fingerprint")
        elif features['device_risk'] == 'medium':
            risk_factors.append("Unknown device characteristics")
        
        # Velocity analysis
        if features['velocity_risk'] == 'high':
            risk_factors.append("High transaction velocity detected")
        elif features['velocity_ratio'] > 0.5:
            risk_factors.append("Unusual spending pattern")
        
        # Account analysis
        if features['account_age_days'] < 30:
            risk_factors.append("New account (high risk)")
        elif features['account_age_days'] < 90:
            risk_factors.append("Recent account creation")
        
        # Payment method analysis
        if features['payment_method'] in ['crypto', 'prepaid']:
            risk_factors.append("High-risk payment method")
        
        # If no specific risk factors but score is high
        if not risk_factors and fraud_score > 70:
            risk_factors.append("Multiple minor risk indicators detected")
        elif not risk_factors:
            risk_factors.append("No significant risk factors detected")
        
        return risk_factors
    
    def _get_feature_analysis(self, features):
        """Get detailed feature analysis for debugging"""
        return {
            'amount_category': 'high' if features['amount'] > 1000 else 'medium' if features['amount'] > 100 else 'low',
            'time_category': 'unusual' if features['is_night'] or features['is_weekend'] else 'normal',
            'geo_risk': features['country_risk'],
            'email_risk': features['email_domain_risk'],
            'device_risk': features['device_risk'],
            'velocity_risk': features['velocity_risk']
        }
    
    def save_models(self):
        """Save all trained models and preprocessing objects"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Save individual models
            for model_name, model in self.models.items():
                model_path = os.path.join(self.models_dir, f'{model_name}_model_{timestamp}.joblib')
                joblib.dump(model, model_path)
            
            # Save preprocessing objects
            scaler_path = os.path.join(self.models_dir, f'scalers_{timestamp}.joblib')
            joblib.dump(self.scalers, scaler_path)
            
            encoders_path = os.path.join(self.models_dir, f'label_encoders_{timestamp}.joblib')
            joblib.dump(self.label_encoders, encoders_path)
            
            # Save metadata
            metadata = {
                'feature_columns': self.feature_columns,
                'ensemble_weights': self.ensemble_weights,
                'feature_importance': self.feature_importance,
                'model_configs': {k: v['name'] for k, v in self.model_configs.items()},
                'timestamp': timestamp,
                'training_date': datetime.now().isoformat()
            }
            
            metadata_path = os.path.join(self.models_dir, f'model_metadata_{timestamp}.json')
            with open(metadata_path, 'w') as f:
                json.dump(metadata, f, indent=2)
            
            # Create symlinks to latest models
            for model_name in self.models.keys():
                latest_path = os.path.join(self.models_dir, f'{model_name}_model_latest.joblib')
                current_path = os.path.join(self.models_dir, f'{model_name}_model_{timestamp}.joblib')
                if os.path.exists(latest_path):
                    os.remove(latest_path)
                os.symlink(os.path.basename(current_path), latest_path)
            
            # Latest preprocessing objects
            for obj_name in ['scalers', 'label_encoders']:
                latest_path = os.path.join(self.models_dir, f'{obj_name}_latest.joblib')
                current_path = os.path.join(self.models_dir, f'{obj_name}_{timestamp}.joblib')
                if os.path.exists(latest_path):
                    os.remove(latest_path)
                os.symlink(os.path.basename(current_path), latest_path)
            
            logger.info(f"Models saved successfully with timestamp {timestamp}")
            
        except Exception as e:
            logger.error(f"Error saving models: {str(e)}")
    
    def load_models(self):
        """Load the latest trained models"""
        try:
            # Try to load latest models
            for model_name in self.model_configs.keys():
                model_path = os.path.join(self.models_dir, f'{model_name}_model_latest.joblib')
                if os.path.exists(model_path):
                    self.models[model_name] = joblib.load(model_path)
            
            # Load preprocessing objects
            scalers_path = os.path.join(self.models_dir, 'scalers_latest.joblib')
            if os.path.exists(scalers_path):
                self.scalers = joblib.load(scalers_path)
            
            encoders_path = os.path.join(self.models_dir, 'label_encoders_latest.joblib')
            if os.path.exists(encoders_path):
                self.label_encoders = joblib.load(encoders_path)
            
            # Load metadata
            metadata_files = [f for f in os.listdir(self.models_dir) if f.startswith('model_metadata_')]
            if metadata_files:
                latest_metadata = sorted(metadata_files)[-1]
                metadata_path = os.path.join(self.models_dir, latest_metadata)
                with open(metadata_path, 'r') as f:
                    metadata = json.load(f)
                    self.feature_columns = metadata.get('feature_columns', [])
                    self.ensemble_weights = metadata.get('ensemble_weights', {})
                    self.feature_importance = metadata.get('feature_importance', {})
            
            if self.models:
                logger.info(f"Loaded {len(self.models)} trained models")
            else:
                logger.info("No existing models found, will need to train")
                
        except Exception as e:
            logger.warning(f"Error loading models: {str(e)}")
            logger.info("Will train new models")
    
    def get_model_info(self):
        """Get information about loaded models"""
        return {
            'models_loaded': list(self.models.keys()),
            'feature_columns': self.feature_columns,
            'ensemble_weights': self.ensemble_weights,
            'model_count': len(self.models),
            'feature_importance': self.feature_importance
        }