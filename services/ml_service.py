"""
MODULE 5 (Part 2): ML-Based Shortlisting Service
Uses a Random Forest classifier trained on historical application data.
Falls back gracefully if no model is trained yet.
"""

import os
import joblib
import numpy as np
from datetime import datetime

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'ml_model.pkl')
SCALER_PATH = os.path.join(os.path.dirname(__file__), 'ml_scaler.pkl')


def _extract_features(application_data: dict, skill_match_pct: float) -> np.ndarray:
    """Convert application dict into ML feature vector."""
    cgpa = float(application_data.get('cgpa') or 0)
    exp_months = float(application_data.get('experience_months') or 0)
    projects = float(application_data.get('projects_count') or 0)
    avail_weeks = float(application_data.get('availability_weeks') or 0)
    has_github = 1.0 if application_data.get('github_url') else 0.0
    has_linkedin = 1.0 if application_data.get('linkedin_url') else 0.0
    has_resume = 1.0 if application_data.get('resume_filename') else 0.0
    skills_count = len([s for s in (application_data.get('skills') or '').split(',') if s.strip()])

    return np.array([[
        skill_match_pct,
        cgpa,
        exp_months,
        projects,
        avail_weeks,
        has_github,
        has_linkedin,
        has_resume,
        skills_count
    ]])


def predict(application_data: dict, skill_match_pct: float) -> dict:
    """
    Returns:
      {
        'prediction': int,       # 1=shortlist, 0=reject, -1=no model
        'confidence': float,     # probability of shortlist
        'model_used': bool
      }
    """
    if not os.path.exists(MODEL_PATH):
        return {'prediction': -1, 'confidence': 0.0, 'model_used': False}

    try:
        model = joblib.load(MODEL_PATH)
        features = _extract_features(application_data, skill_match_pct)

        if os.path.exists(SCALER_PATH):
            scaler = joblib.load(SCALER_PATH)
            features = scaler.transform(features)

        prediction = int(model.predict(features)[0])
        proba = model.predict_proba(features)[0]
        confidence = round(float(proba[prediction]), 4)

        return {'prediction': prediction, 'confidence': confidence, 'model_used': True}
    except Exception as e:
        print(f'[ML Service] Prediction error: {e}')
        return {'prediction': -1, 'confidence': 0.0, 'model_used': False}


def train_model(applications) -> dict:
    """
    Train the Random Forest classifier on historical applications.
    Only uses applications with status 'Selected' or 'Rejected'.

    Args:
        applications: list of Application model objects

    Returns:
        {'success': bool, 'accuracy': float, 'samples': int, 'message': str}
    """
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.model_selection import train_test_split
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import accuracy_score

    labeled = [a for a in applications if a.status in ('Selected', 'Rejected')]
    if len(labeled) < 10:
        return {
            'success': False,
            'accuracy': 0.0,
            'samples': len(labeled),
            'message': f'Need at least 10 labeled samples (Selected/Rejected). Currently: {len(labeled)}'
        }

    X, y = [], []
    for app in labeled:
        features = _extract_features(
            {
                'cgpa': app.cgpa,
                'experience_months': app.experience_months,
                'projects_count': app.projects_count,
                'availability_weeks': app.availability_weeks,
                'github_url': app.github_url,
                'linkedin_url': app.linkedin_url,
                'resume_filename': app.resume_filename,
                'skills': app.skills,
            },
            app.skill_match_pct
        )
        X.append(features[0])
        y.append(1 if app.status == 'Selected' else 0)

    X = np.array(X)
    y = np.array(y)

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    if len(set(y)) < 2:
        return {
            'success': False,
            'accuracy': 0.0,
            'samples': len(labeled),
            'message': 'Need both Selected and Rejected samples to train.'
        }

    X_train, X_test, y_train, y_test = train_test_split(
        X_scaled, y, test_size=0.2, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        random_state=42,
        class_weight='balanced'
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    accuracy = round(accuracy_score(y_test, y_pred), 4)

    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)

    return {
        'success': True,
        'accuracy': accuracy,
        'samples': len(labeled),
        'message': f'Model trained successfully. Accuracy: {accuracy*100:.1f}%'
    }


def get_model_info() -> dict:
    """Return info about the current trained model."""
    if not os.path.exists(MODEL_PATH):
        return {'trained': False, 'path': MODEL_PATH}

    mtime = os.path.getmtime(MODEL_PATH)
    return {
        'trained': True,
        'path': MODEL_PATH,
        'trained_at': datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M'),
        'size_kb': round(os.path.getsize(MODEL_PATH) / 1024, 1)
    }
