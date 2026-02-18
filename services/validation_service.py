"""
MODULE 2: Advanced Incomplete Detection
Validates that all mandatory fields are present and properly filled.
"""

MANDATORY_FIELDS = [
    ('full_name',          'Full Name'),
    ('email',              'Email Address'),
    ('phone',              'Phone Number'),
    ('college',            'College / University'),
    ('skills',             'Skills'),
    ('preferred_role',     'Preferred Role'),
    ('availability_weeks', 'Availability (weeks)'),
]

OPTIONAL_SCORED_FIELDS = [
    ('cgpa',           5),
    ('department',     3),
    ('linkedin_url',   3),
    ('github_url',     4),
    ('cover_letter',   5),
    ('projects_count', 5),
    ('resume_filename',10),
]


def validate_application(data: dict) -> dict:
    """
    Returns a dict with:
      - is_complete (bool)
      - missing_fields (list)
      - completeness_score (float 0-100)
      - warnings (list)
    """
    missing = []
    warnings = []

    # ── Mandatory field check ──────────────────────────────────────
    for field, label in MANDATORY_FIELDS:
        value = data.get(field)
        if value is None or str(value).strip() == '' or value == 0:
            missing.append(label)

    # ── Basic format validation ────────────────────────────────────
    email = data.get('email', '')
    if email and '@' not in email:
        warnings.append('Email format appears invalid.')

    phone = str(data.get('phone', ''))
    digits = ''.join(c for c in phone if c.isdigit())
    if phone and len(digits) < 10:
        warnings.append('Phone number should have at least 10 digits.')

    cgpa = data.get('cgpa')
    if cgpa is not None:
        try:
            cgpa_val = float(cgpa)
            if not (0.0 <= cgpa_val <= 10.0):
                warnings.append('CGPA should be between 0 and 10.')
        except (ValueError, TypeError):
            warnings.append('CGPA must be a numeric value.')

    skills = data.get('skills', '')
    if skills and len([s for s in skills.split(',') if s.strip()]) < 1:
        warnings.append('Please list at least one skill.')

    # ── Completeness score ─────────────────────────────────────────
    # Mandatory fields = 60 points total
    mandatory_score = 60.0 * (len(MANDATORY_FIELDS) - len(missing)) / len(MANDATORY_FIELDS)

    # Optional fields = 40 points total
    optional_score = 0.0
    total_optional_weight = sum(w for _, w in OPTIONAL_SCORED_FIELDS)
    for field, weight in OPTIONAL_SCORED_FIELDS:
        value = data.get(field)
        if value and str(value).strip() not in ('', '0', 'None'):
            optional_score += weight
    optional_score = 40.0 * optional_score / total_optional_weight

    completeness_score = round(mandatory_score + optional_score, 2)

    return {
        'is_complete': len(missing) == 0,
        'missing_fields': missing,
        'completeness_score': completeness_score,
        'warnings': warnings,
    }
