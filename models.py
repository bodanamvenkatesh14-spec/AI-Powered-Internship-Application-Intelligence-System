from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from flask_bcrypt import Bcrypt

db = SQLAlchemy()
bcrypt = Bcrypt()


# ─────────────────────────────────────────────
# HR / Admin User Model
# ─────────────────────────────────────────────
class HRUser(UserMixin, db.Model):
    __tablename__ = 'hr_users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='hr')  # 'hr' or 'admin'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<HRUser {self.username}>'


# ─────────────────────────────────────────────
# Role Criteria Model (Dynamic Role Table)
# ─────────────────────────────────────────────
class RoleCriteria(db.Model):
    __tablename__ = 'role_criteria'

    id = db.Column(db.Integer, primary_key=True)
    role_name = db.Column(db.String(100), unique=True, nullable=False)
    required_skills = db.Column(db.Text, nullable=False)   # comma-separated
    min_cgpa = db.Column(db.Float, default=6.0)
    min_score = db.Column(db.Integer, default=50)
    openings = db.Column(db.Integer, default=5)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_skills_list(self):
        return [s.strip().lower() for s in self.required_skills.split(',')]

    def __repr__(self):
        return f'<RoleCriteria {self.role_name}>'


# ─────────────────────────────────────────────
# Application Model
# ─────────────────────────────────────────────
class Application(db.Model):
    __tablename__ = 'applications'

    id = db.Column(db.Integer, primary_key=True)

    # Personal Info
    full_name = db.Column(db.String(150), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    college = db.Column(db.String(200), nullable=False)
    department = db.Column(db.String(100))
    graduation_year = db.Column(db.Integer)
    cgpa = db.Column(db.Float)

    # Application Details
    preferred_role = db.Column(db.String(100), nullable=False)
    skills = db.Column(db.Text, nullable=False)         # comma-separated
    experience_months = db.Column(db.Integer, default=0)
    projects_count = db.Column(db.Integer, default=0)
    availability_weeks = db.Column(db.Integer, default=8)
    linkedin_url = db.Column(db.String(300))
    github_url = db.Column(db.String(300))
    cover_letter = db.Column(db.Text)
    resume_filename = db.Column(db.String(300))
    resume_hash = db.Column(db.String(64))              # SHA-256 of resume

    # Scoring & Status
    completeness_score = db.Column(db.Float, default=0.0)
    rule_score = db.Column(db.Float, default=0.0)
    ml_prediction = db.Column(db.Integer, default=-1)   # -1=not run, 0=reject, 1=shortlist
    ml_confidence = db.Column(db.Float, default=0.0)
    final_score = db.Column(db.Float, default=0.0)
    skill_match_pct = db.Column(db.Float, default=0.0)

    # Status
    status = db.Column(db.String(30), default='Submitted')
    # Submitted | Under Review | Shortlisted | Interview Scheduled
    # Selected | Rejected | Duplicate | Incomplete

    duplicate_of_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=True)
    duplicate_type = db.Column(db.String(30))           # Strong | Resume | Possible

    # Timestamps
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    reviewed_at = db.Column(db.DateTime)

    # Email notifications
    email_sent = db.Column(db.Boolean, default=False)
    email_type = db.Column(db.String(50))

    # Relationships
    status_logs = db.relationship('StatusLog', backref='application', lazy=True,
                                  foreign_keys='StatusLog.application_id')

    def get_skills_list(self):
        return [s.strip().lower() for s in self.skills.split(',') if s.strip()]

    def __repr__(self):
        return f'<Application {self.full_name} - {self.status}>'


# ─────────────────────────────────────────────
# Audit / Status Log Model
# ─────────────────────────────────────────────
class StatusLog(db.Model):
    __tablename__ = 'status_logs'

    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey('applications.id'), nullable=False)
    old_status = db.Column(db.String(30))
    new_status = db.Column(db.String(30))
    changed_by = db.Column(db.String(80))   # username or 'system'
    notes = db.Column(db.Text)
    changed_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f'<StatusLog {self.application_id}: {self.old_status}→{self.new_status}>'
