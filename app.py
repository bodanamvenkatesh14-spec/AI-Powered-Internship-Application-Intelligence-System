"""
Smart Internship Application Analysis & Shortlisting System
Main Flask Application Entry Point
"""

import os
from flask import Flask, redirect, url_for
from flask_login import LoginManager

from config import config
from models import db, bcrypt, HRUser, RoleCriteria
from services.email_service import mail
from routes.application_routes import application_bp
from routes.hr_routes import hr_bp


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # ── Extensions ─────────────────────────────────────────────────
    db.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)

    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'hr.login'
    login_manager.login_message = 'Please log in to access the HR portal.'
    login_manager.login_message_category = 'warning'

    @login_manager.user_loader
    def load_user(user_id):
        return HRUser.query.get(int(user_id))

    # ── Blueprints ─────────────────────────────────────────────────
    app.register_blueprint(application_bp)
    app.register_blueprint(hr_bp)

    # ── Root redirect ──────────────────────────────────────────────
    @app.route('/')
    def index():
        return redirect(url_for('application.apply_form'))

    # ── DB Init & Seed ─────────────────────────────────────────────
    with app.app_context():
        db.create_all()
        _seed_initial_data()

    return app


def _seed_initial_data():
    """Seed default admin user and role criteria if not present."""
    # Default admin
    if not HRUser.query.filter_by(username='admin').first():
        admin = HRUser(username='admin', email='admin@ats.local', role='admin')
        admin.set_password('Admin@123')
        db.session.add(admin)
        print('[SEED] Created default admin user: admin / Admin@123')

    # Default HR user
    if not HRUser.query.filter_by(username='hr').first():
        hr = HRUser(username='hr', email='hr@ats.local', role='hr')
        hr.set_password('HR@123')
        db.session.add(hr)
        print('[SEED] Created default HR user: hr / HR@123')

    # Default role criteria
    default_roles = [
        {
            'role_name': 'Python Developer',
            'required_skills': 'Python, SQL, Git, Django, REST API',
            'min_cgpa': 7.5,
            'min_score': 60,
            'openings': 5,
            'description': 'Backend development using Python and Django/Flask.'
        },
        {
            'role_name': 'AI/ML Intern',
            'required_skills': 'Python, Machine Learning, Data Science, NumPy, Pandas, Scikit-learn',
            'min_cgpa': 8.0,
            'min_score': 70,
            'openings': 3,
            'description': 'Work on AI/ML projects and data pipelines.'
        },
        {
            'role_name': 'Web Developer',
            'required_skills': 'HTML, CSS, JavaScript, React, Node.js',
            'min_cgpa': 7.0,
            'min_score': 55,
            'openings': 4,
            'description': 'Frontend and full-stack web development.'
        },
        {
            'role_name': 'Data Analyst',
            'required_skills': 'Python, SQL, Excel, Power BI, Statistics',
            'min_cgpa': 7.0,
            'min_score': 55,
            'openings': 3,
            'description': 'Data analysis, visualization, and reporting.'
        },
        {
            'role_name': 'DevOps Intern',
            'required_skills': 'Linux, Docker, Git, CI/CD, AWS',
            'min_cgpa': 7.5,
            'min_score': 60,
            'openings': 2,
            'description': 'Infrastructure, deployment, and automation.'
        },
    ]

    for role_data in default_roles:
        if not RoleCriteria.query.filter_by(role_name=role_data['role_name']).first():
            role = RoleCriteria(**role_data)
            db.session.add(role)

    db.session.commit()
    print('[SEED] Default roles seeded.')


if __name__ == '__main__':
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=5000)
