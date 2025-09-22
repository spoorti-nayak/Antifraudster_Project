import os
import json
import pickle
import pandas as pd
import numpy as np
from sklearn.svm import SVC
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from django.conf import settings
from .advanced_detector import AdvancedFraudDetector

import joblib
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class FraudDetector(AdvancedFraudDetector):
    """Backward compatible fraud detector using advanced multi-model approach"""
    
    def __init__(self):
        super().__init__()
        
    def analyze_transaction(self, transaction_data):
        """Main analysis method - now uses ensemble of multiple models"""
        return super().analyze_transaction(transaction_data)


class FraudDetector:
    def __init__(self):
        self.model = None
        self.scaler = None
        self.label_encoders = {}
        self.feature_columns = []
        self.models_dir = getattr(settings, 'ML_MODELS_DIR', 'ml_models')
        
        if not os.path.exists(self.models_dir):
            os.makedirs(self.models_dir)
        
        self.load_model()
    
    def load_model(self):
        """Load trained model or train a new one"""
        model_path = os.path.join(self.models_dir, 'fraud_model.joblib')
        scaler_path = os.path.join(self.models_dir, 'scaler.joblib')
        encoders_path = os.path.join(self.models_dir, 'label_encoders.joblib')
        
        try:
            if all(os.path.exists(p) for p in [model_path, scaler_path, encoders_path]):
                self.model = joblib.load(model_path)
                self.scaler = joblib.load(scaler_path)
                self.label_encoders = joblib.load(encoders_path)
                logger.info("Loaded existing fraud detection model")
            else:
                logger.info("Training new fraud detection model")
                self.train_model()
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            self.train_model()
    
    def generate_synthetic_data(self, n_samples=10000):
        """Generate synthetic fraud detection dataset"""
        np.random.seed(42)
        
        data = []
        
        for i in range(n_samples):
            # Generate legitimate transactions (70%)
            if np.random.random() < 0.7:
                amount = np.random.lognormal(mean=3, sigma=1.5)  # Realistic amounts
                hour = np.random.choice(range(8, 22), p=np.ones(14)/14)  # Business hours
                country_risk = np.random.choice(['low', 'medium'], p=[0.8, 0.2])
                payment_method = np.random.choice(['credit_card', 'debit_card', 'paypal'], p=[0.5, 0.3, 0.2])
                email_domain_risk = np.random.choice(['low', 'medium'], p=[0.9, 0.1])
                ip_country_match = np.random.choice([True, False], p=[0.9, 0.1])
                velocity_risk = np.random.choice(['low', 'medium'], p=[0.8, 0.2])
                device_risk = np.random.choice(['low', 'medium'], p=[0.85, 0.15])
                is_fraud = 0
            
            # Generate fraudulent transactions (30%)
            else:
                amount = np.random.lognormal(mean=4, sigma=2)  # Higher amounts
                hour = np.random.choice(range(24))  # Any time
                country_risk = np.random.choice(['medium', 'high'], p=[0.3, 0.7])
                payment_method = np.random.choice(['credit_card', 'debit_card', 'paypal'], p=[0.6, 0.2, 0.2])
                email_domain_risk = np.random.choice(['medium', 'high'], p=[0.4, 0.6])
                ip_country_match = np.random.choice([True, False], p=[0.3, 0.7])
                velocity_risk = np.random.choice(['medium', 'high'], p=[0.3, 0.7])
                device_risk = np.random.choice(['medium', 'high'], p=[0.4, 0.6])
                is_fraud = 1
            
            data.append({
                'amount': min(amount, 10000),  # Cap at 10k
                'hour': hour,
                'country_risk': country_risk,
                'payment_method': payment_method,
                'email_domain_risk': email_domain_risk,
                'ip_country_match': ip_country_match,
                'velocity_risk': velocity_risk,
                'device_risk': device_risk,
                'is_fraud': is_fraud
            })
        
        return pd.DataFrame(data)
    
    def train_model(self):
        """Train the fraud detection model"""
        try:
            # Generate synthetic training data
            df = self.generate_synthetic_data()
            
            # Prepare features
            categorical_columns = ['country_risk', 'payment_method', 'email_domain_risk', 
                                 'velocity_risk', 'device_risk']
            numerical_columns = ['amount', 'hour']
            boolean_columns = ['ip_country_match']
            
            # Encode categorical variables
            for col in categorical_columns:
                le = LabelEncoder()
                df[col] = le.fit_transform(df[col])
                self.label_encoders[col] = le
            
            # Convert boolean to int
            for col in boolean_columns:
                df[col] = df[col].astype(int)
            
            # Prepare feature matrix
            self.feature_columns = numerical_columns + categorical_columns + boolean_columns
            X = df[self.feature_columns]
            y = df['is_fraud']
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Scale features
            self.scaler = StandardScaler()
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)
            
            # Train SVM model
            self.model = SVC(
                kernel='rbf',
                C=1.0,
                gamma='scale',
                probability=True,  # Enable probability predictions
                random_state=42
            )
            
            self.model.fit(X_train_scaled, y_train)
            
            # Evaluate model
            y_pred = self.model.predict(X_test_scaled)
            accuracy = accuracy_score(y_test, y_pred)
            
            logger.info(f"Model trained with accuracy: {accuracy:.4f}")
            print(f"Model Accuracy: {accuracy:.4f}")
            print("\nClassification Report:")
            print(classification_report(y_test, y_pred))
            
            # Save model
            self.save_model()
            
        except Exception as e:
            logger.error(f"Error training model: {e}")
            raise
    
    def save_model(self):
        """Save trained model and preprocessors"""
        try:
            model_path = os.path.join(self.models_dir, 'fraud_model.joblib')
            scaler_path = os.path.join(self.models_dir, 'scaler.joblib')
            encoders_path = os.path.join(self.models_dir, 'label_encoders.joblib')
            
            joblib.dump(self.model, model_path)
            joblib.dump(self.scaler, scaler_path)
            joblib.dump(self.label_encoders, encoders_path)
            
            logger.info("Model saved successfully")
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def extract_features(self, transaction_data):
        """Extract features from transaction data"""
        try:
            # Extract hour from current time (in production, this would come from transaction timestamp)
            current_hour = datetime.now().hour
            
            # Risk assessment based on various factors
            country_risk = self.assess_country_risk(transaction_data.get('billing_country', 'US'))
            email_domain_risk = self.assess_email_domain_risk(transaction_data.get('customer_email', ''))
            ip_country_match = self.assess_ip_country_match(
                transaction_data.get('customer_ip', ''),
                transaction_data.get('billing_country', 'US')
            )
            velocity_risk = self.assess_velocity_risk(transaction_data)
            device_risk = self.assess_device_risk(transaction_data.get('device_fingerprint', ''))
            
            features = {
                'amount': float(transaction_data.get('amount', 0)),
                'hour': current_hour,
                'country_risk': country_risk,
                'payment_method': transaction_data.get('payment_method', 'credit_card'),
                'email_domain_risk': email_domain_risk,
                'ip_country_match': ip_country_match,
                'velocity_risk': velocity_risk,
                'device_risk': device_risk
            }
            
            return features
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            # Return default safe features
            return {
                'amount': float(transaction_data.get('amount', 0)),
                'hour': 12,
                'country_risk': 'low',
                'payment_method': 'credit_card',
                'email_domain_risk': 'low',
                'ip_country_match': True,
                'velocity_risk': 'low',
                'device_risk': 'low'
            }
    
    def assess_country_risk(self, country_code):
        """Assess country risk level"""
        high_risk_countries = ['NG', 'PK', 'BD', 'GH', 'KE']  # Example high-risk countries
        medium_risk_countries = ['CN', 'RU', 'BR', 'IN', 'MX']  # Example medium-risk countries
        
        if country_code in high_risk_countries:
            return 'high'
        elif country_code in medium_risk_countries:
            return 'medium'
        else:
            return 'low'
    
    def assess_email_domain_risk(self, email):
        """Assess email domain risk"""
        if not email or '@' not in email:
            return 'high'
        
        domain = email.split('@')[1].lower()
        
        # Trusted domains
        trusted_domains = ['gmail.com', 'yahoo.com', 'outlook.com', 'hotmail.com', 'aol.com']
        # Suspicious patterns
        suspicious_patterns = ['temp', 'disposable', '10minute', 'guerilla']
        
        if domain in trusted_domains:
            return 'low'
        elif any(pattern in domain for pattern in suspicious_patterns):
            return 'high'
        else:
            return 'medium'
    
    def assess_ip_country_match(self, ip_address, billing_country):
        """Assess if IP country matches billing country (simplified)"""
        # In production, you'd use a real IP geolocation service
        # For now, we'll simulate this with random logic
        return np.random.choice([True, False], p=[0.8, 0.2])
    
    def assess_velocity_risk(self, transaction_data):
        """Assess transaction velocity risk"""
        # In production, this would check recent transaction patterns
        # For now, we'll assess based on amount
        amount = float(transaction_data.get('amount', 0))
        
        if amount > 1000:
            return 'high'
        elif amount > 500:
            return 'medium'
        else:
            return 'low'
    
    def assess_device_risk(self, device_fingerprint):
        """Assess device risk"""
        # In production, this would analyze device fingerprint patterns
        if not device_fingerprint:
            return 'medium'
        elif len(device_fingerprint) < 20:  # Too simple fingerprint
            return 'high'
        else:
            return 'low'
    
    def analyze_transaction(self, transaction_data):
        """Analyze transaction for fraud"""
        try:
            if not self.model:
                raise Exception("Model not loaded")
            
            # Extract features
            features = self.extract_features(transaction_data)
            
            # Prepare feature vector
            feature_vector = []
            for col in self.feature_columns:
                if col in ['country_risk', 'payment_method', 'email_domain_risk', 'velocity_risk', 'device_risk']:
                    # Encode categorical variables
                    if col in self.label_encoders:
                        try:
                            encoded_value = self.label_encoders[col].transform([features[col]])[0]
                        except ValueError:
                            # Handle unseen categories
                            encoded_value = 0
                    else:
                        encoded_value = 0
                    feature_vector.append(encoded_value)
                else:
                    feature_vector.append(features[col])
            
            # Scale features
            feature_vector = np.array(feature_vector).reshape(1, -1)
            feature_vector_scaled = self.scaler.transform(feature_vector)
            
            # Make prediction
            fraud_probability = self.model.predict_proba(feature_vector_scaled)[0][1]
            fraud_score = fraud_probability * 100
            
            # Determine status
            if fraud_score >= 80:
                status = 'fraudulent'
                recommendation = 'Block transaction immediately'
            elif fraud_score >= 60:
                status = 'suspicious'
                recommendation = 'Require additional verification'
            else:
                status = 'safe'
                recommendation = 'Process normally'
            
            # Generate risk factors explanation
            risk_factors = self.generate_risk_factors(features, fraud_score)
            
            return {
                'fraud_score': round(fraud_score, 2),
                'status': status,
                'recommendation': recommendation,
                'risk_factors': risk_factors,
                'features_analyzed': features
            }
            
        except Exception as e:
            logger.error(f"Error analyzing transaction: {e}")
            return {
                'fraud_score': 50.0,
                'status': 'suspicious',
                'recommendation': 'Manual review required',
                'risk_factors': ['Analysis error - manual review needed'],
                'error': str(e)
            }
    
    def generate_risk_factors(self, features, fraud_score):
        """Generate explainable risk factors"""
        risk_factors = []
        
        # Amount-based risk
        amount = features['amount']
        if amount > 1000:
            risk_factors.append(f"High transaction amount: ${amount:.2f}")
        elif amount < 5:
            risk_factors.append(f"Unusually low amount: ${amount:.2f}")
        
        # Time-based risk
        hour = features['hour']
        if hour < 6 or hour > 22:
            risk_factors.append(f"Transaction at unusual hour: {hour}:00")
        
        # Country risk
        if features['country_risk'] == 'high':
            risk_factors.append("High-risk country detected")
        elif features['country_risk'] == 'medium':
            risk_factors.append("Medium-risk country detected")
        
        # Email risk
        if features['email_domain_risk'] == 'high':
            risk_factors.append("Suspicious email domain")
        elif features['email_domain_risk'] == 'medium':
            risk_factors.append("Uncommon email domain")
        
        # IP/Country mismatch
        if not features['ip_country_match']:
            risk_factors.append("IP location doesn't match billing country")
        
        # Velocity risk
        if features['velocity_risk'] == 'high':
            risk_factors.append("High transaction velocity detected")
        
        # Device risk
        if features['device_risk'] == 'high':
            risk_factors.append("Suspicious device fingerprint")
        
        # If no specific risk factors but score is high
        if not risk_factors and fraud_score > 70:
            risk_factors.append("Multiple minor risk indicators detected")
        elif not risk_factors:
            risk_factors.append("No significant risk factors detected")
        
        return risk_factors