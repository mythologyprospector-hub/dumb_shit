#!/usr/bin/env python3
"""
Akasha ML Classifier - Pattern Recognition Engine
Version 1.0 - "The Learning Mind"

Machine learning for Akasha event classification and pattern detection.

Philosophy:
  - Learn from observations
  - Detect anomalies automatically
  - Classify unknown samples
  - Improve over time

Capabilities:
  - Binary classification (benign/suspicious)
  - Multi-class malware family detection
  - Anomaly detection
  - Feature extraction from events
  - Model training and inference
  - Explainable AI (feature importance)

Models:
  - Random Forest (fast, interpretable)
  - Gradient Boosting (high accuracy)
  - Neural Networks (complex patterns)
  - Isolation Forest (anomaly detection)
"""

import json
import pickle
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
import hashlib
from collections import defaultdict, Counter
import numpy as np

try:
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, IsolationForest
    from sklearn.neural_network import MLPClassifier
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
    from sklearn.preprocessing import StandardScaler, LabelEncoder
    from sklearn.feature_extraction.text import TfidfVectorizer
    import sklearn
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("Warning: scikit-learn not available. Install with: pip install scikit-learn")


class AkashaMLClassifier:
    """
    ML classifier for Akasha events and observations.
    
    Features extracted from:
      - Function call patterns
      - API usage sequences
      - Network behavior
      - System call patterns
      - String characteristics
      - Control flow metrics
      
    Output:
      - Classification predictions
      - Confidence scores
      - Feature importance
      - Anomaly scores
    """
    
    def __init__(self, analyst_id: str, model_type: str = 'random_forest'):
        """
        Initialize ML classifier.
        
        Args:
            analyst_id: Analyst identifier
            model_type: Model type (random_forest, gradient_boosting, neural_net, isolation_forest)
        """
        if not SKLEARN_AVAILABLE:
            raise RuntimeError("scikit-learn not available")
        
        self.analyst_id = analyst_id
        self.model_type = model_type
        self.session_id = self._generate_session_id()
        
        # Initialize model
        self.model = self._create_model(model_type)
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        
        # Feature configuration
        self.feature_names: List[str] = []
        self.is_trained = False
        
        # Statistics
        self.samples_trained = 0
        self.samples_classified = 0
        self.accuracy_history: List[float] = []
    
    def _generate_session_id(self) -> str:
        """Generate session ID."""
        timestamp = datetime.utcnow().isoformat()
        blob = f"{self.analyst_id}:{timestamp}"
        return hashlib.sha256(blob.encode()).hexdigest()[:16]
    
    def _create_model(self, model_type: str):
        """Create ML model based on type."""
        if model_type == 'random_forest':
            return RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42,
                n_jobs=-1
            )
        elif model_type == 'gradient_boosting':
            return GradientBoostingClassifier(
                n_estimators=100,
                max_depth=5,
                learning_rate=0.1,
                random_state=42
            )
        elif model_type == 'neural_net':
            return MLPClassifier(
                hidden_layer_sizes=(128, 64, 32),
                activation='relu',
                max_iter=500,
                random_state=42
            )
        elif model_type == 'isolation_forest':
            return IsolationForest(
                n_estimators=100,
                contamination=0.1,
                random_state=42
            )
        else:
            raise ValueError(f"Unknown model type: {model_type}")
    
    def extract_features(self, events: List[Dict]) -> np.ndarray:
        """
        Extract ML features from Akasha events.
        
        Args:
            events: List of Akasha events
            
        Returns:
            Feature matrix (n_samples x n_features)
        """
        features = []
        
        for event_group in events:
            # Group can be single event or list of events for one sample
            if isinstance(event_group, dict):
                event_group = [event_group]
            
            feature_vector = self._extract_sample_features(event_group)
            features.append(feature_vector)
        
        features_array = np.array(features)
        
        # Store feature names if first time
        if not self.feature_names and len(features) > 0:
            self.feature_names = [f"feature_{i}" for i in range(features_array.shape[1])]
        
        return features_array
    
    def _extract_sample_features(self, events: List[Dict]) -> List[float]:
        """
        Extract features for a single sample (multiple events).
        
        Returns:
            Feature vector
        """
        features = []
        
        # Event counts by type
        event_types = Counter(e.get('event_type', 'unknown') for e in events)
        features.extend([
            event_types.get('function_call_observed', 0),
            event_types.get('syscall_observed', 0),
            event_types.get('network_packet_observed', 0),
            event_types.get('memory_operation_observed', 0),
            event_types.get('crypto_operation_observed', 0)
        ])
        
        # Tool diversity
        tools_used = set(e.get('tool', 'unknown') for e in events)
        features.append(len(tools_used))
        
        # Observation diversity
        confidence_levels = [e.get('confidence', 'unknown') for e in events]
        features.append(len(set(confidence_levels)))
        
        # Network features
        network_events = [e for e in events if 'network' in e.get('event_type', '')]
        features.extend([
            len(network_events),
            len(set(e.get('payload', {}).get('dst_ip', '') for e in network_events)),
            len(set(e.get('payload', {}).get('dst_port', 0) for e in network_events))
        ])
        
        # Crypto features
        crypto_events = [e for e in events if 'crypto' in e.get('event_type', '')]
        features.append(len(crypto_events))
        
        # JNI features (for Android)
        jni_events = [e for e in events if 'jni' in e.get('event_type', '')]
        features.append(len(jni_events))
        
        # String features
        string_events = [e for e in events if 'string' in e.get('event_type', '')]
        features.extend([
            len(string_events),
            sum(len(e.get('payload', {}).get('value', '')) for e in string_events) / max(1, len(string_events))
        ])
        
        # Temporal features
        timestamps = [e.get('timestamp', '') for e in events if e.get('timestamp')]
        if len(timestamps) > 1:
            # Time span (very rough approximation)
            features.append(1.0)
        else:
            features.append(0.0)
        
        # Suspicion indicators
        suspicious_keywords = ['inject', 'hook', 'decrypt', 'obfuscate', 'payload', 'exploit']
        suspicion_count = 0
        for event in events:
            event_str = json.dumps(event).lower()
            suspicion_count += sum(1 for kw in suspicious_keywords if kw in event_str)
        features.append(suspicion_count)
        
        # API call patterns
        api_calls = []
        for event in events:
            if 'function_name' in event.get('payload', {}):
                api_calls.append(event['payload']['function_name'])
        features.extend([
            len(api_calls),
            len(set(api_calls))
        ])
        
        # Memory features
        memory_events = [e for e in events if 'memory' in e.get('event_type', '')]
        features.extend([
            len([e for e in memory_events if e.get('payload', {}).get('operation') == 'malloc']),
            len([e for e in memory_events if e.get('payload', {}).get('operation') == 'free'])
        ])
        
        return features
    
    def train(self, 
             training_data: List[Dict],
             labels: List[str],
             test_size: float = 0.2) -> Dict:
        """
        Train the classifier.
        
        Args:
            training_data: List of event groups
            labels: Corresponding labels
            test_size: Test set proportion
            
        Returns:
            Training metrics
        """
        print(f"\n🧠 Training {self.model_type} classifier...")
        print(f"   Samples: {len(training_data)}")
        print(f"   Classes: {set(labels)}")
        
        # Extract features
        X = self.extract_features(training_data)
        
        # Encode labels
        y = self.label_encoder.fit_transform(labels)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train model
        self.model.fit(X_train_scaled, y_train)
        
        # Evaluate
        train_score = self.model.score(X_train_scaled, y_train)
        test_score = self.model.score(X_test_scaled, y_test)
        
        # Predictions
        y_pred = self.model.predict(X_test_scaled)
        
        # Get class names
        class_names = self.label_encoder.classes_
        
        # Classification report
        report = classification_report(
            y_test, y_pred,
            target_names=class_names,
            output_dict=True
        )
        
        # Confusion matrix
        cm = confusion_matrix(y_test, y_pred)
        
        # Cross-validation
        cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=5)
        
        self.is_trained = True
        self.samples_trained = len(training_data)
        self.accuracy_history.append(test_score)
        
        metrics = {
            'train_accuracy': train_score,
            'test_accuracy': test_score,
            'cv_mean': cv_scores.mean(),
            'cv_std': cv_scores.std(),
            'classification_report': report,
            'confusion_matrix': cm.tolist(),
            'class_names': class_names.tolist()
        }
        
        print(f"\n✅ Training complete!")
        print(f"   Train accuracy: {train_score:.3f}")
        print(f"   Test accuracy: {test_score:.3f}")
        print(f"   CV mean: {cv_scores.mean():.3f} (+/- {cv_scores.std():.3f})")
        
        return metrics
    
    def classify(self, events: List[Dict]) -> Tuple[str, float, Dict]:
        """
        Classify events.
        
        Args:
            events: Events to classify
            
        Returns:
            (predicted_label, confidence, details)
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        # Extract features
        X = self.extract_features([events])
        X_scaled = self.scaler.transform(X)
        
        # Predict
        prediction = self.model.predict(X_scaled)[0]
        label = self.label_encoder.inverse_transform([prediction])[0]
        
        # Get confidence (probability)
        if hasattr(self.model, 'predict_proba'):
            probas = self.model.predict_proba(X_scaled)[0]
            confidence = probas[prediction]
            class_probabilities = {
                self.label_encoder.inverse_transform([i])[0]: float(p)
                for i, p in enumerate(probas)
            }
        else:
            confidence = 1.0
            class_probabilities = {label: 1.0}
        
        self.samples_classified += 1
        
        details = {
            'class_probabilities': class_probabilities,
            'feature_count': X.shape[1],
            'model_type': self.model_type
        }
        
        return label, confidence, details
    
    def detect_anomaly(self, events: List[Dict]) -> Tuple[bool, float]:
        """
        Detect if events are anomalous.
        
        Args:
            events: Events to check
            
        Returns:
            (is_anomaly, anomaly_score)
        """
        if self.model_type != 'isolation_forest':
            raise RuntimeError("Anomaly detection requires isolation_forest model")
        
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        # Extract features
        X = self.extract_features([events])
        X_scaled = self.scaler.transform(X)
        
        # Predict (-1 = anomaly, 1 = normal)
        prediction = self.model.predict(X_scaled)[0]
        
        # Get anomaly score
        score = self.model.score_samples(X_scaled)[0]
        
        is_anomaly = (prediction == -1)
        
        return is_anomaly, float(score)
    
    def get_feature_importance(self) -> List[Tuple[str, float]]:
        """
        Get feature importance rankings.
        
        Returns:
            List of (feature_name, importance) tuples
        """
        if not self.is_trained:
            raise RuntimeError("Model not trained")
        
        if not hasattr(self.model, 'feature_importances_'):
            return []
        
        importances = self.model.feature_importances_
        
        feature_importance = list(zip(self.feature_names, importances))
        feature_importance.sort(key=lambda x: x[1], reverse=True)
        
        return feature_importance
    
    def save_model(self, path: Path):
        """Save model to disk."""
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'label_encoder': self.label_encoder,
            'feature_names': self.feature_names,
            'model_type': self.model_type,
            'is_trained': self.is_trained,
            'samples_trained': self.samples_trained,
            'analyst_id': self.analyst_id
        }
        
        with open(path, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"💾 Model saved to {path}")
    
    def load_model(self, path: Path):
        """Load model from disk."""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.label_encoder = model_data['label_encoder']
        self.feature_names = model_data['feature_names']
        self.model_type = model_data['model_type']
        self.is_trained = model_data['is_trained']
        self.samples_trained = model_data['samples_trained']
        
        print(f"📂 Model loaded from {path}")
        print(f"   Type: {self.model_type}")
        print(f"   Trained on: {self.samples_trained} samples")
    
    def generate_report(self) -> Dict:
        """Generate ML session report."""
        report = {
            'event_type': 'ml_classification_report',
            'session_id': self.session_id,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'analyst_id': self.analyst_id,
            
            'model_type': self.model_type,
            'is_trained': self.is_trained,
            'samples_trained': self.samples_trained,
            'samples_classified': self.samples_classified,
            'feature_count': len(self.feature_names),
            
            'tool': 'akasha_ml',
            'confidence': 'high' if self.is_trained else 'none'
        }
        
        if self.is_trained and self.accuracy_history:
            report['latest_accuracy'] = self.accuracy_history[-1]
        
        return report


def main():
    """Demo ML classifier."""
    import sys
    
    if len(sys.argv) < 2:
        print("Akasha ML Classifier v1.0")
        print("\nUsage:")
        print("  ml_classifier.py train <events.json> <labels.txt> <analyst>")
        print("  ml_classifier.py classify <events.json> <model.pkl>")
        print("  ml_classifier.py anomaly <events.json> <model.pkl>")
        print("\nExamples:")
        print("  ml_classifier.py train training_data.json labels.txt alice")
        print("  ml_classifier.py classify unknown.json trained_model.pkl")
        sys.exit(1)
    
    if not SKLEARN_AVAILABLE:
        print("❌ scikit-learn not available")
        sys.exit(1)
    
    command = sys.argv[1]
    
    if command == 'train':
        if len(sys.argv) < 5:
            print("Usage: train <events.json> <labels.txt> <analyst>")
            sys.exit(1)
        
        events_file = Path(sys.argv[2])
        labels_file = Path(sys.argv[3])
        analyst = sys.argv[4]
        
        # Load data
        with open(events_file) as f:
            training_data = json.load(f)
        
        with open(labels_file) as f:
            labels = [line.strip() for line in f]
        
        # Create and train
        classifier = AkashaMLClassifier(analyst, model_type='random_forest')
        metrics = classifier.train(training_data, labels)
        
        print("\n📊 Training Metrics:")
        print(json.dumps(metrics, indent=2, default=str))
        
        # Save model
        classifier.save_model(Path('akasha_model.pkl'))
        
        # Feature importance
        importance = classifier.get_feature_importance()
        print("\n🎯 Top Features:")
        for name, imp in importance[:10]:
            print(f"   {name}: {imp:.4f}")
    
    elif command == 'classify':
        if len(sys.argv) < 4:
            print("Usage: classify <events.json> <model.pkl>")
            sys.exit(1)
        
        events_file = Path(sys.argv[2])
        model_file = Path(sys.argv[3])
        
        # Load events
        with open(events_file) as f:
            events = json.load(f)
        
        # Load model
        classifier = AkashaMLClassifier('analyst')
        classifier.load_model(model_file)
        
        # Classify
        label, confidence, details = classifier.classify(events)
        
        print(f"\n🎯 Classification Result:")
        print(f"   Label: {label}")
        print(f"   Confidence: {confidence:.3f}")
        print(f"\n   Class Probabilities:")
        for cls, prob in details['class_probabilities'].items():
            print(f"      {cls}: {prob:.3f}")


if __name__ == '__main__':
    main()
