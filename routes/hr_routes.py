"""
HR Routes – Protected endpoints for HR/Admin dashboard and management.
"""

from datetime import datetime
from functools import wraps
from flask import (Blueprint, request, jsonify, render_template,
                   redirect, url_for, flash, session, current_app)
from flask_login import login_user, logout_user, login_required, current_user

from models import db, Application, HRUser, RoleCriteria, StatusLog
from services.ml_service import train_model, get_model_info
from services.email_service import send_email, get_template_key_for_status

hr_bp = Blueprint('hr', __name__, url_prefix='/hr')


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Admin access required.', 'danger')
            return redirect(url_for('hr.dashboard'))
        return f(*args, **kwargs)
    return decorated


# ── Auth ───────────────────────────────────────────────────────────
@hr_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('hr.dashboard'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = HRUser.query.filter_by(username=username, is_active=True).first()

        if user and user.check_password(password):
            login_user(user)
            flash(f'Welcome back, {user.username}!', 'success')
            return redirect(url_for('hr.dashboard'))
        flash('Invalid credentials. Please try again.', 'danger')

    return render_template('hr/login.html')


@hr_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('hr.login'))


# ── MODULE 8: HR Analytics Dashboard ──────────────────────────────
@hr_bp.route('/dashboard')
@login_required
def dashboard():
    total = Application.query.count()

    # Status distribution
    from sqlalchemy import func
    status_dist = db.session.query(
        Application.status, func.count(Application.id)
    ).group_by(Application.status).all()

    # Role distribution
    role_dist = db.session.query(
        Application.preferred_role, func.count(Application.id)
    ).group_by(Application.preferred_role).all()

    # College distribution (top 10)
    college_dist = db.session.query(
        Application.college, func.count(Application.id)
    ).group_by(Application.college).order_by(func.count(Application.id).desc()).limit(10).all()

    # Skill demand analysis
    all_apps = Application.query.all()
    skill_counter = {}
    for app in all_apps:
        for skill in app.get_skills_list():
            skill_counter[skill] = skill_counter.get(skill, 0) + 1
    top_skills = sorted(skill_counter.items(), key=lambda x: x[1], reverse=True)[:15]

    # Averages
    shortlisted = Application.query.filter_by(status='Shortlisted').all()
    selected = Application.query.filter_by(status='Selected').all()
    duplicates = Application.query.filter(Application.duplicate_type.isnot(None)).count()

    avg_cgpa_shortlisted = (
        round(sum(a.cgpa for a in shortlisted if a.cgpa) / len(shortlisted), 2)
        if shortlisted else 0
    )
    selection_rate = round(len(selected) / total * 100, 1) if total else 0
    duplicate_rate = round(duplicates / total * 100, 1) if total else 0

    # Recent applications
    recent = Application.query.order_by(Application.submitted_at.desc()).limit(10).all()

    # ML model info
    model_info = get_model_info()

    return render_template('hr/dashboard.html',
        total=total,
        status_dist=dict(status_dist),
        role_dist=dict(role_dist),
        college_dist=college_dist,
        top_skills=top_skills,
        avg_cgpa_shortlisted=avg_cgpa_shortlisted,
        selection_rate=selection_rate,
        duplicate_rate=duplicate_rate,
        shortlisted_count=len(shortlisted),
        selected_count=len(selected),
        duplicates_count=duplicates,
        recent=recent,
        model_info=model_info,
    )


# ── Applications List ──────────────────────────────────────────────
@hr_bp.route('/applications')
@login_required
def applications():
    status_filter = request.args.get('status', '')
    role_filter = request.args.get('role', '')
    search = request.args.get('search', '')
    page = request.args.get('page', 1, type=int)

    query = Application.query

    if status_filter:
        query = query.filter_by(status=status_filter)
    if role_filter:
        query = query.filter_by(preferred_role=role_filter)
    if search:
        query = query.filter(
            Application.full_name.ilike(f'%{search}%') |
            Application.email.ilike(f'%{search}%') |
            Application.college.ilike(f'%{search}%')
        )

    query = query.order_by(Application.submitted_at.desc())
    pagination = query.paginate(
        page=page,
        per_page=current_app.config.get('APPLICATIONS_PER_PAGE', 20),
        error_out=False
    )

    roles = RoleCriteria.query.filter_by(is_active=True).all()
    statuses = ['Submitted', 'Under Review', 'Shortlisted', 'Interview Scheduled',
                'Selected', 'Rejected', 'Duplicate', 'Incomplete']

    return render_template('hr/applications.html',
        applications=pagination.items,
        pagination=pagination,
        roles=roles,
        statuses=statuses,
        current_status=status_filter,
        current_role=role_filter,
        search=search,
    )


# ── Application Detail ─────────────────────────────────────────────
@hr_bp.route('/applications/<int:app_id>')
@login_required
def application_detail(app_id):
    app_obj = Application.query.get_or_404(app_id)
    logs = StatusLog.query.filter_by(application_id=app_id).order_by(StatusLog.changed_at).all()
    statuses = ['Under Review', 'Shortlisted', 'Interview Scheduled',
                'Selected', 'Rejected']
    return render_template('hr/application_detail.html',
                           application=app_obj, logs=logs, statuses=statuses)


# ── Update Application Status ──────────────────────────────────────
@hr_bp.route('/applications/<int:app_id>/status', methods=['POST'])
@login_required
def update_status(app_id):
    app_obj = Application.query.get_or_404(app_id)
    new_status = request.form.get('status', '').strip()
    notes = request.form.get('notes', '').strip()
    send_notification = request.form.get('send_email') == 'on'

    valid_statuses = ['Under Review', 'Shortlisted', 'Interview Scheduled',
                      'Selected', 'Rejected', 'Incomplete']
    if new_status not in valid_statuses:
        flash('Invalid status.', 'danger')
        return redirect(url_for('hr.application_detail', app_id=app_id))

    old_status = app_obj.status
    app_obj.status = new_status
    app_obj.reviewed_at = datetime.utcnow()

    log = StatusLog(
        application_id=app_obj.id,
        old_status=old_status,
        new_status=new_status,
        changed_by=current_user.username,
        notes=notes
    )
    db.session.add(log)
    db.session.commit()

    if send_notification:
        template_key = get_template_key_for_status(new_status)
        if template_key:
            ctx = {
                'name': app_obj.full_name,
                'role': app_obj.preferred_role,
                'app_id': app_obj.id,
                'score': round(app_obj.rule_score, 1),
                'missing_fields': [],
                'original_id': app_obj.duplicate_of_id or '',
                'interview_date': 'TBD',
                'interview_mode': 'Online',
                'interview_link': 'Link will be shared',
                'duration': app_obj.availability_weeks,
                'start_date': 'TBD',
                'stipend': 'As per company policy',
            }
            result = send_email(app_obj.email, template_key, ctx)
            if result['success']:
                app_obj.email_sent = True
                app_obj.email_type = template_key
                db.session.commit()
                flash(f'Status updated to {new_status} and email sent.', 'success')
            else:
                flash(f'Status updated but email failed: {result["message"]}', 'warning')
        else:
            flash(f'Status updated to {new_status}.', 'success')
    else:
        flash(f'Status updated to {new_status}.', 'success')

    return redirect(url_for('hr.application_detail', app_id=app_id))


# ── Role Criteria Management ───────────────────────────────────────
@hr_bp.route('/roles')
@login_required
def manage_roles():
    roles = RoleCriteria.query.all()
    return render_template('hr/roles.html', roles=roles)


@hr_bp.route('/roles/add', methods=['POST'])
@login_required
def add_role():
    role = RoleCriteria(
        role_name=request.form.get('role_name', '').strip(),
        required_skills=request.form.get('required_skills', '').strip(),
        min_cgpa=float(request.form.get('min_cgpa') or 6.0),
        min_score=int(request.form.get('min_score') or 50),
        openings=int(request.form.get('openings') or 5),
        description=request.form.get('description', '').strip(),
    )
    db.session.add(role)
    db.session.commit()
    flash(f'Role "{role.role_name}" added successfully.', 'success')
    return redirect(url_for('hr.manage_roles'))


@hr_bp.route('/roles/<int:role_id>/toggle', methods=['POST'])
@login_required
def toggle_role(role_id):
    role = RoleCriteria.query.get_or_404(role_id)
    role.is_active = not role.is_active
    db.session.commit()
    flash(f'Role "{role.role_name}" {"activated" if role.is_active else "deactivated"}.', 'info')
    return redirect(url_for('hr.manage_roles'))


# ── ML Model Training ──────────────────────────────────────────────
@hr_bp.route('/ml/train', methods=['POST'])
@login_required
@admin_required
def train_ml():
    all_apps = Application.query.all()
    result = train_model(all_apps)
    if result['success']:
        flash(f'✅ ML Model trained! Accuracy: {result["accuracy"]*100:.1f}% on {result["samples"]} samples.', 'success')
    else:
        flash(f'⚠️ Training failed: {result["message"]}', 'warning')
    return redirect(url_for('hr.dashboard'))


# ── Bulk Shortlisting ──────────────────────────────────────────────
@hr_bp.route('/bulk-shortlist', methods=['POST'])
@login_required
def bulk_shortlist():
    threshold = float(request.form.get('threshold', 60))
    apps = Application.query.filter_by(status='Under Review').all()
    count = 0
    for app_obj in apps:
        if app_obj.rule_score >= threshold:
            old = app_obj.status
            app_obj.status = 'Shortlisted'
            log = StatusLog(
                application_id=app_obj.id,
                old_status=old,
                new_status='Shortlisted',
                changed_by=current_user.username,
                notes=f'Bulk shortlisted (threshold: {threshold})'
            )
            db.session.add(log)
            count += 1
    db.session.commit()
    flash(f'✅ Bulk shortlisted {count} applications with score ≥ {threshold}.', 'success')
    return redirect(url_for('hr.applications', status='Shortlisted'))


# ── Analytics API (JSON) ───────────────────────────────────────────
@hr_bp.route('/api/analytics')
@login_required
def analytics_api():
    from sqlalchemy import func
    status_dist = dict(db.session.query(
        Application.status, func.count(Application.id)
    ).group_by(Application.status).all())

    role_dist = dict(db.session.query(
        Application.preferred_role, func.count(Application.id)
    ).group_by(Application.preferred_role).all())

    college_dist = db.session.query(
        Application.college, func.count(Application.id)
    ).group_by(Application.college).order_by(func.count(Application.id).desc()).limit(10).all()

    all_apps = Application.query.all()
    skill_counter = {}
    for app in all_apps:
        for skill in app.get_skills_list():
            skill_counter[skill] = skill_counter.get(skill, 0) + 1
    top_skills = sorted(skill_counter.items(), key=lambda x: x[1], reverse=True)[:15]

    return jsonify({
        'total': Application.query.count(),
        'status_distribution': status_dist,
        'role_distribution': role_dist,
        'college_distribution': [{'college': c, 'count': n} for c, n in college_dist],
        'top_skills': [{'skill': s, 'count': n} for s, n in top_skills],
    })


# ── HR User Management (Admin only) ───────────────────────────────
@hr_bp.route('/users')
@login_required
@admin_required
def manage_users():
    users = HRUser.query.all()
    return render_template('hr/users.html', users=users)


@hr_bp.route('/users/add', methods=['POST'])
@login_required
@admin_required
def add_user():
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '')
    role = request.form.get('role', 'hr')

    if HRUser.query.filter_by(username=username).first():
        flash('Username already exists.', 'danger')
        return redirect(url_for('hr.manage_users'))

    user = HRUser(username=username, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    flash(f'User "{username}" created successfully.', 'success')
    return redirect(url_for('hr.manage_users'))
