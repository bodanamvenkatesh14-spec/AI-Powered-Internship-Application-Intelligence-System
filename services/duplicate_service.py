"""
MODULE 3: Advanced Duplicate Detection
Three-level duplicate detection:
  1. Strong Duplicate  – same email OR phone
  2. Resume Duplicate  – same resume SHA-256 hash
  3. Possible Duplicate – fuzzy name match (≥85%) + same college
"""

import hashlib
from fuzzywuzzy import fuzz
from models import Application, db


def compute_resume_hash(file_bytes: bytes) -> str:
    """Return SHA-256 hex digest of resume file bytes."""
    return hashlib.sha256(file_bytes).hexdigest()


def check_duplicates(data: dict, resume_hash: str = None,
                     exclude_id: int = None) -> dict:
    """
    Check for duplicates against existing applications.

    Returns:
      {
        'is_duplicate': bool,
        'duplicate_type': str | None,   # 'Strong' | 'Resume' | 'Possible'
        'duplicate_of_id': int | None,
        'message': str
      }
    """
    query = Application.query
    if exclude_id:
        query = query.filter(Application.id != exclude_id)

    existing = query.all()

    # ── Level 1: Strong Duplicate ──────────────────────────────────
    email = (data.get('email') or '').strip().lower()
    phone_digits = ''.join(c for c in str(data.get('phone', '')) if c.isdigit())

    for app in existing:
        existing_email = (app.email or '').strip().lower()
        existing_phone = ''.join(c for c in str(app.phone or '') if c.isdigit())

        if email and existing_email == email:
            return {
                'is_duplicate': True,
                'duplicate_type': 'Strong',
                'duplicate_of_id': app.id,
                'message': f'Strong duplicate: same email as application #{app.id} ({app.full_name}).'
            }
        if phone_digits and len(phone_digits) >= 10 and existing_phone == phone_digits:
            return {
                'is_duplicate': True,
                'duplicate_type': 'Strong',
                'duplicate_of_id': app.id,
                'message': f'Strong duplicate: same phone as application #{app.id} ({app.full_name}).'
            }

    # ── Level 2: Resume Duplicate ──────────────────────────────────
    if resume_hash:
        for app in existing:
            if app.resume_hash and app.resume_hash == resume_hash:
                return {
                    'is_duplicate': True,
                    'duplicate_type': 'Resume',
                    'duplicate_of_id': app.id,
                    'message': f'Resume duplicate: identical resume as application #{app.id} ({app.full_name}).'
                }

    # ── Level 3: Possible Duplicate ────────────────────────────────
    name = (data.get('full_name') or '').strip()
    college = (data.get('college') or '').strip().lower()

    for app in existing:
        existing_name = (app.full_name or '').strip()
        existing_college = (app.college or '').strip().lower()

        name_ratio = fuzz.token_sort_ratio(name.lower(), existing_name.lower())
        college_match = (college and existing_college and
                         fuzz.partial_ratio(college, existing_college) >= 80)

        if name_ratio >= 85 and college_match:
            return {
                'is_duplicate': True,
                'duplicate_type': 'Possible',
                'duplicate_of_id': app.id,
                'message': (f'Possible duplicate: name similarity {name_ratio}% '
                            f'with application #{app.id} ({app.full_name}) from same college.')
            }

    return {
        'is_duplicate': False,
        'duplicate_type': None,
        'duplicate_of_id': None,
        'message': 'No duplicates found.'
    }
