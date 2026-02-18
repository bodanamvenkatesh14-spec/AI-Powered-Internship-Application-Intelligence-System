"""
MODULE 4 & 5 (Part 1): Dynamic Role-Based Rule Scoring
Reads role criteria from the database and calculates a rule-based score.
"""

from models import RoleCriteria


# ── Weights for each scoring component ────────────────────────────
WEIGHT_SKILL_MATCH  = 40   # out of 100
WEIGHT_CGPA         = 25
WEIGHT_EXPERIENCE   = 20
WEIGHT_PROJECTS     = 10
WEIGHT_AVAILABILITY  = 5


def calculate_score(application_data: dict) -> dict:
    """
    Calculates rule-based score for an application.

    Returns:
      {
        'rule_score': float (0-100),
        'skill_match_pct': float (0-100),
        'breakdown': dict,
        'role_criteria': RoleCriteria | None
      }
    """
    preferred_role = (application_data.get('preferred_role') or '').strip()
    role_criteria = RoleCriteria.query.filter(
        RoleCriteria.role_name.ilike(f'%{preferred_role}%'),
        RoleCriteria.is_active == True
    ).first()

    applicant_skills = [
        s.strip().lower()
        for s in (application_data.get('skills') or '').split(',')
        if s.strip()
    ]

    # ── Skill Match Score ──────────────────────────────────────────
    if role_criteria:
        required_skills = role_criteria.get_skills_list()
        if required_skills:
            matched = sum(1 for rs in required_skills
                          if any(rs in skill or skill in rs
                                 for skill in applicant_skills))
            skill_match_pct = round(100.0 * matched / len(required_skills), 2)
        else:
            skill_match_pct = 50.0  # no criteria defined → neutral
    else:
        # No role criteria found – score based on skill count
        skill_match_pct = min(100.0, len(applicant_skills) * 12.5)

    skill_score = WEIGHT_SKILL_MATCH * skill_match_pct / 100.0

    # ── CGPA Score ─────────────────────────────────────────────────
    cgpa = float(application_data.get('cgpa') or 0)
    min_cgpa = role_criteria.min_cgpa if role_criteria else 6.0
    if cgpa >= 9.0:
        cgpa_score = WEIGHT_CGPA
    elif cgpa >= min_cgpa:
        cgpa_score = WEIGHT_CGPA * (cgpa - min_cgpa) / (10.0 - min_cgpa)
    else:
        cgpa_score = 0.0

    # ── Experience Score ───────────────────────────────────────────
    exp_months = int(application_data.get('experience_months') or 0)
    if exp_months >= 12:
        exp_score = WEIGHT_EXPERIENCE
    elif exp_months >= 6:
        exp_score = WEIGHT_EXPERIENCE * 0.75
    elif exp_months >= 3:
        exp_score = WEIGHT_EXPERIENCE * 0.5
    elif exp_months > 0:
        exp_score = WEIGHT_EXPERIENCE * 0.25
    else:
        exp_score = 0.0

    # ── Projects Score ─────────────────────────────────────────────
    projects = int(application_data.get('projects_count') or 0)
    proj_score = min(WEIGHT_PROJECTS, projects * (WEIGHT_PROJECTS / 5.0))

    # ── Availability Score ─────────────────────────────────────────
    avail_weeks = int(application_data.get('availability_weeks') or 0)
    if avail_weeks >= 12:
        avail_score = WEIGHT_AVAILABILITY
    elif avail_weeks >= 8:
        avail_score = WEIGHT_AVAILABILITY * 0.8
    elif avail_weeks >= 4:
        avail_score = WEIGHT_AVAILABILITY * 0.5
    else:
        avail_score = 0.0

    rule_score = round(skill_score + cgpa_score + exp_score + proj_score + avail_score, 2)

    return {
        'rule_score': rule_score,
        'skill_match_pct': skill_match_pct,
        'role_criteria': role_criteria,
        'breakdown': {
            'skill_score':  round(skill_score, 2),
            'cgpa_score':   round(cgpa_score, 2),
            'exp_score':    round(exp_score, 2),
            'proj_score':   round(proj_score, 2),
            'avail_score':  round(avail_score, 2),
        }
    }
