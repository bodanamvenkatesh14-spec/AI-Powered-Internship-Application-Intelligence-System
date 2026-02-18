"""
Application Routes – Public-facing endpoints for submitting and tracking applications.
"""

import os
from datetime import datetime
from flask import (Blueprint, request, jsonify, render_template,
                   redirect, url_for, flash, current_app)
from werkzeug.utils import secure_filename

from models import db, Application, StatusLog, RoleCriteria
from services.validation_service import validate_application
from services.duplicate_service import check_duplicates, compute_resume_hash
from services.scoring_service import calculate_score
from services.ml_service import predict
from services.email_service import send_email, get_template_key_for_status
from config import Config

application_bp = Blueprint('application', __name__)

ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx'}


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def _log_status_change(app_obj, old_status, new_status, changed_by='system', notes=''):
    log = StatusLog(
        application_id=app_obj.id,
        old_status=old_status,
        new_status=new_status,
        changed_by=changed_by,
        notes=notes
    )
    db.session.add(log)


# ── GET: Application Form ──────────────────────────────────────────
@application_bp.route('/apply', methods=['GET'])
def apply_form():
    roles = RoleCriteria.query.filter_by(is_active=True).all()
    return render_template('apply.html', roles=roles)


# ── POST: Submit Application ───────────────────────────────────────
@application_bp.route('/apply', methods=['POST'])
def submit_application():
    data = request.form.to_dict()
    resume_hash = None
    resume_filename = None

    # ── Handle resume upload ───────────────────────────────────────
    if 'resume' in request.files:
        file = request.files['resume']
        if file and file.filename and allowed_file(file.filename):
            file_bytes = file.read()
            resume_hash = compute_resume_hash(file_bytes)
            filename = secure_filename(file.filename)
            upload_dir = os.path.join(current_app.root_path,
                                      current_app.config['UPLOAD_FOLDER'])
            os.makedirs(upload_dir, exist_ok=True)
            filepath = os.path.join(upload_dir, filename)
            with open(filepath, 'wb') as f:
                f.write(file_bytes)
            resume_filename = filename

    data['resume_filename'] = resume_filename
    data['resume_hash'] = resume_hash

    # ── MODULE 2: Completeness Check ──────────────────────────────
    validation = validate_application(data)

    # ── MODULE 3: Duplicate Check ──────────────────────────────────
    dup_result = check_duplicates(data, resume_hash=resume_hash)

    # ── MODULE 4 & 5: Scoring ─────────────────────────────────────
    scoring = calculate_score(data)
    rule_score = scoring['rule_score']
    skill_match_pct = scoring['skill_match_pct']

    # ── ML Prediction ─────────────────────────────────────────────
    ml_result = predict(data, skill_match_pct)

    # ── Determine Status ───────────────────────────────────────────
    if not validation['is_complete']:
        status = 'Incomplete'
    elif dup_result['is_duplicate'] and dup_result['duplicate_type'] == 'Strong':
        status = 'Duplicate'
    elif dup_result['is_duplicate'] and dup_result['duplicate_type'] == 'Resume':
        status = 'Duplicate'
    else:
        # Hybrid shortlisting
        threshold = current_app.config.get('SHORTLIST_SCORE_THRESHOLD', 60)
        role_criteria = scoring.get('role_criteria')
        if role_criteria:
            threshold = role_criteria.min_score

        ml_ok = ml_result['prediction'] in (1, -1)  # -1 = no model, give benefit of doubt
        if rule_score >= threshold and ml_ok:
            status = 'Shortlisted'
        else:
            status = 'Under Review'

    # ── Possible duplicate → keep but flag ────────────────────────
    if (dup_result['is_duplicate'] and
            dup_result['duplicate_type'] == 'Possible' and
            status not in ('Incomplete', 'Duplicate')):
        status = 'Under Review'  # HR should manually verify

    # ── Create Application Record ──────────────────────────────────
    app_obj = Application(
        full_name=data.get('full_name', ''),
        email=data.get('email', ''),
        phone=data.get('phone', ''),
        college=data.get('college', ''),
        department=data.get('department', ''),
        graduation_year=data.get('graduation_year') or None,
        cgpa=float(data.get('cgpa') or 0),
        preferred_role=data.get('preferred_role', ''),
        skills=data.get('skills', ''),
        experience_months=int(data.get('experience_months') or 0),
        projects_count=int(data.get('projects_count') or 0),
        availability_weeks=int(data.get('availability_weeks') or 8),
        linkedin_url=data.get('linkedin_url', ''),
        github_url=data.get('github_url', ''),
        cover_letter=data.get('cover_letter', ''),
        resume_filename=resume_filename,
        resume_hash=resume_hash,
        completeness_score=validation['completeness_score'],
        rule_score=rule_score,
        ml_prediction=ml_result['prediction'],
        ml_confidence=ml_result['confidence'],
        final_score=rule_score,
        skill_match_pct=skill_match_pct,
        status=status,
        duplicate_of_id=dup_result.get('duplicate_of_id'),
        duplicate_type=dup_result.get('duplicate_type'),
    )
    db.session.add(app_obj)
    db.session.flush()  # get ID before commit

    _log_status_change(app_obj, None, status, 'system',
                       f'Auto-processed on submission. Score: {rule_score}')
    db.session.commit()

    # ── MODULE 7: Send Email ───────────────────────────────────────
    template_key = get_template_key_for_status(status)
    if template_key:
        ctx = {
            'name': app_obj.full_name,
            'role': app_obj.preferred_role,
            'app_id': app_obj.id,
            'score': round(rule_score, 1),
            'missing_fields': validation.get('missing_fields', []),
            'original_id': dup_result.get('duplicate_of_id', ''),
        }
        email_result = send_email(app_obj.email, template_key, ctx)
        app_obj.email_sent = email_result['success']
        app_obj.email_type = template_key
        db.session.commit()

    # ── Response ───────────────────────────────────────────────────
    if request.is_json or request.headers.get('Accept') == 'application/json':
        return jsonify({
            'success': True,
            'application_id': app_obj.id,
            'status': status,
            'rule_score': rule_score,
            'skill_match_pct': skill_match_pct,
            'ml_prediction': ml_result['prediction'],
            'completeness_score': validation['completeness_score'],
            'missing_fields': validation.get('missing_fields', []),
            'duplicate': dup_result,
            'scoring_breakdown': scoring['breakdown'],
        }), 201

    flash(f'Application submitted successfully! ID: #{app_obj.id} | Status: {status}', 'success')
    return redirect(url_for('application.track_application', app_id=app_obj.id))


# ── GET: Track Application Status ─────────────────────────────────
@application_bp.route('/track/<int:app_id>', methods=['GET'])
def track_application(app_id):
    app_obj = Application.query.get_or_404(app_id)
    logs = StatusLog.query.filter_by(application_id=app_id).order_by(StatusLog.changed_at).all()
    return render_template('track.html', application=app_obj, logs=logs)


# ── GET: List all active roles ─────────────────────────────────────
@application_bp.route('/roles', methods=['GET'])
def list_roles():
    roles = RoleCriteria.query.filter_by(is_active=True).all()
    return jsonify([{
        'id': r.id,
        'role_name': r.role_name,
        'required_skills': r.required_skills,
        'min_cgpa': r.min_cgpa,
        'min_score': r.min_score,
        'openings': r.openings,
        'description': r.description,
    } for r in roles])
