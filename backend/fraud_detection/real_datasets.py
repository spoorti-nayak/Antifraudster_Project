import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
import requests
import zipfile
import io
from django.conf import settings

class DatasetLoader:
    """Load and preprocess real fraud detection datasets"""
    
    def __init__(self):
        self.datasets = {
            'synthetic_financial': self.load_synthetic_financial_dataset,
            'ieee_fraud': self.load_ieee_fraud_simulation,
            'credit_card': self.load_credit_card_simulation
        }
    
    def load_synthetic_financial_dataset(self):
        """Load a comprehensive synthetic financial fraud dataset"""
        # This creates a more sophisticated synthetic dataset
        # In production, you would load real anonymized data
        
        np.random.seed(42)
        n_samples = 100000
        
        # Create realistic transaction patterns
        legitimate_txns = int(n_samples * 0.8)
        fraud_txns = n_samples - legitimate_txns
        
        data = []
        
        # Generate legitimate transactions
        for i in range(legitimate_txns):
            # Normal spending patterns
            amount = np.random.lognormal(mean=3.2, sigma=1.1)
            amount = min(amount, 3000)  # Cap at reasonable amount
            
            # Business hours preference
            hour = np.random.choice(range(6, 23), p=self._business_hour_probs())
            
            # Consistent user behavior
            user_id = np.random.randint(1, 10000)
            merchant_category = np.random.choice(['grocery', 'gas', 'restaurant', 'retail', 'online'])
            
            # Geographic consistency
            country = np.random.choice(['US', 'CA', 'GB', 'AU', 'DE'], p=[0.6, 0.15, 0.1, 0.1, 0.05])
            
            data.append({
                'user_id': user_id,
                'amount': round(amount, 2),
                'hour': hour,
                'day_of_week': np.random.randint(0, 7),
                'merchant_category': merchant_category,
                'country': country,
                'payment_method': np.random.choice(['credit', 'debit', 'paypal'], p=[0.5, 0.3, 0.2]),
                'is_weekend': 1 if np.random.randint(0, 7) >= 5 else 0,
                'transaction_count_1d': np.random.poisson(2),
                'transaction_count_7d': np.random.poisson(12),
                'account_age_days': np.random.exponential(500) + 30,
                'failed_attempts_24h': np.random.poisson(0.1),
                'is_fraud': 0
            })
        
        # Generate fraudulent transactions
        for i in range(fraud_txns):
            # Fraud patterns - higher amounts, unusual times, etc.
            amount = np.random.lognormal(mean=4.0, sigma=1.5)
            amount = min(amount, 10000)
            
            # Random hours, but preference for night
            hour = np.random.choice(range(24))
            if np.random.random() < 0.4:  # 40% happen at night
                hour = np.random.choice(range(0, 6) + range(22, 24))
            
            user_id = np.random.randint(1, 10000)
            
            data.append({
                'user_id': user_id,
                'amount': round(amount, 2),
                'hour': hour,
                'day_of_week': np.random.randint(0, 7),
                'merchant_category': np.random.choice(['online', 'atm', 'gas', 'retail']),
                'country': np.random.choice(['US', 'NG', 'PK', 'RU', 'CN'], p=[0.3, 0.2, 0.2, 0.15, 0.15]),
                'payment_method': np.random.choice(['credit', 'debit', 'crypto'], p=[0.6, 0.2, 0.2]),
                'is_weekend': 1 if np.random.randint(0, 7) >= 5 else 0,
                'transaction_count_1d': np.random.poisson(8),  # Higher velocity
                'transaction_count_7d': np.random.poisson(30),
                'account_age_days': np.random.exponential(100) + 1,  # Newer accounts
                'failed_attempts_24h': np.random.poisson(2),  # More failures
                'is_fraud': 1
            })
        
        df = pd.DataFrame(data)
        
        # Add derived features
        df['amount_log'] = np.log1p(df['amount'])
        df['is_night'] = (df['hour'] < 6) | (df['hour'] > 22)
        df['velocity_ratio'] = df['transaction_count_1d'] / np.maximum(df['transaction_count_7d'], 1)
        df['account_age_log'] = np.log1p(df['account_age_days'])
        
        return df.sample(frac=1).reset_index(drop=True)  # Shuffle
    
    def load_ieee_fraud_simulation(self):
        """Simulate IEEE fraud detection dataset structure"""
        np.random.seed(123)
        n_samples = 75000
        
        # This simulates the IEEE fraud detection challenge dataset structure
        data = []
        
        for i in range(n_samples):
            is_fraud = np.random.random() < 0.15  # 15% fraud rate
            
            if is_fraud:
                # Fraud patterns
                transaction_amt = np.random.lognormal(5, 1.5)
                card_type = np.random.choice(['visa', 'mastercard', 'amex'], p=[0.4, 0.4, 0.2])
                addr_match = np.random.choice([0, 1], p=[0.7, 0.3])  # Address mismatch more common
                
            else:
                # Normal patterns  
                transaction_amt = np.random.lognormal(3.5, 1.2)
                card_type = np.random.choice(['visa', 'mastercard', 'discover'], p=[0.5, 0.4, 0.1])
                addr_match = np.random.choice([0, 1], p=[0.2, 0.8])  # Address usually matches
            
            data.append({
                'TransactionAmt': min(transaction_amt, 8000),
                'card1': np.random.randint(1000, 9999),
                'card2': np.random.randint(100, 999),
                'addr1': np.random.randint(100, 500),
                'addr2': np.random.randint(10, 100),
                'card_type': card_type,
                'addr_match': addr_match,
                'day_of_week': np.random.randint(1, 8),
                'hour': np.random.randint(0, 24),
                'P_emaildomain': np.random.choice(['gmail.com', 'yahoo.com', 'hotmail.com', 'other'], 
                                                p=[0.4, 0.3, 0.2, 0.1]),
                'DeviceType': np.random.choice(['desktop', 'mobile', 'tablet'], p=[0.4, 0.5, 0.1]),
                'isFraud': int(is_fraud)
            })
        
        return pd.DataFrame(data)
    
    def load_credit_card_simulation(self):
        """Simulate European credit card fraud dataset"""
        np.random.seed(456) 
        n_samples = 60000
        
        # Simulate PCA-transformed features (like the real dataset)
        fraud_rate = 0.17
        
        legitimate_count = int(n_samples * (1 - fraud_rate))
        fraud_count = n_samples - legitimate_count
        
        # Generate legitimate transactions
        legitimate_data = np.random.multivariate_normal(
            mean=np.zeros(28),
            cov=np.eye(28),
            size=legitimate_count
        )
        
        # Generate fraud transactions (different distribution)
        fraud_data = np.random.multivariate_normal(
            mean=np.random.normal(0, 0.5, 28),  # Slightly different means
            cov=np.eye(28) * 1.2,  # Higher variance
            size=fraud_count
        )
        
        # Create DataFrame
        features = np.vstack([legitimate_data, fraud_data])
        labels = np.hstack([np.zeros(legitimate_count), np.ones(fraud_count)])
        
        # Create column names V1-V28 (like real dataset)
        columns = [f'V{i}' for i in range(1, 29)]
        df = pd.DataFrame(features, columns=columns)
        
        # Add Time and Amount columns
        df['Time'] = np.random.randint(0, 172800, size=n_samples)  # 2 days in seconds
        df['Amount'] = np.random.lognormal(3, 1.5, size=n_samples)
        df['Amount'] = np.where(labels == 1, df['Amount'] * 2, df['Amount'])  # Frauds tend to be larger
        df['Class'] = labels
        
        return df.sample(frac=1).reset_index(drop=True)
    
    def _business_hour_probs(self):
        """Probability distribution for business hours"""
        # Higher probability during business hours (9 AM - 6 PM)
        probs = np.ones(18) * 0.1  # 6 AM to 11 PM
        probs[3:12] = 0.15  # 9 AM to 6 PM get higher probability
        return probs / probs.sum()
    
    def get_available_datasets(self):
        """Get list of available datasets"""
        return list(self.datasets.keys())
    
    def load_dataset(self, dataset_name):
        """Load a specific dataset by name"""
        if dataset_name not in self.datasets:
            raise ValueError(f"Dataset {dataset_name} not available. Choose from: {list(self.datasets.keys())}")
        
        return self.datasets[dataset_name]()