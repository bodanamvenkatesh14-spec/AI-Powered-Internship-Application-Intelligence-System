"""
MODULE 7: Automated Email Communication Service
Sends contextual emails based on application status.
"""

from flask import current_app, render_template_string
from flask_mail import Mail, Message

mail = Mail()

# ── Email Templates ────────────────────────────────────────────────

TEMPLATES = {
    'incomplete': {
        'subject': '⚠️ Action Required: Complete Your Internship Application',
        'body': """
Dear {{ name }},

Thank you for applying for the {{ role }} internship at our organization.

We noticed that your application is incomplete. The following required fields are missing:

{% for field in missing_fields %}
  • {{ field }}
{% endfor %}

Please resubmit your application with all required information to be considered for shortlisting.

Application ID: #{{ app_id }}

Best regards,
HR Team – Internship Recruitment
"""
    },
    'duplicate': {
        'subject': '⚠️ Duplicate Application Detected',
        'body': """
Dear {{ name }},

We have received your application for the {{ role }} internship.

Our system has detected that a similar application already exists in our database (Application #{{ original_id }}).

If you believe this is an error, please contact our HR team with your Application ID: #{{ app_id }}.

Best regards,
HR Team – Internship Recruitment
"""
    },
    'shortlisted': {
        'subject': '🎉 Congratulations! You Have Been Shortlisted',
        'body': """
Dear {{ name }},

We are pleased to inform you that your application for the {{ role }} internship has been shortlisted!

Your Application Score: {{ score }}/100

Next Steps:
  • Our HR team will contact you shortly to schedule an interview.
  • Please keep your phone and email accessible.
  • Review the role requirements and prepare accordingly.

Application ID: #{{ app_id }}

Best of luck!

HR Team – Internship Recruitment
"""
    },
    'interview': {
        'subject': '📅 Interview Invitation – Internship Application',
        'body': """
Dear {{ name }},

We are excited to invite you for an interview for the {{ role }} internship position.

Interview Details:
  Date & Time: {{ interview_date }}
  Mode: {{ interview_mode }}
  Location/Link: {{ interview_link }}

Please confirm your availability by replying to this email.

Application ID: #{{ app_id }}

Best regards,
HR Team – Internship Recruitment
"""
    },
    'selected': {
        'subject': '🌟 Offer Letter – Internship Selection',
        'body': """
Dear {{ name }},

Congratulations! We are thrilled to offer you the {{ role }} internship position.

Details:
  • Duration: {{ duration }} weeks
  • Start Date: {{ start_date }}
  • Stipend: {{ stipend }}

Please reply to confirm your acceptance within 3 business days.

Application ID: #{{ app_id }}

Welcome to the team!

HR Team – Internship Recruitment
"""
    },
    'rejected': {
        'subject': 'Internship Application Update',
        'body': """
Dear {{ name }},

Thank you for your interest in the {{ role }} internship at our organization.

After careful review of all applications, we regret to inform you that we are unable to move forward with your application at this time.

We encourage you to:
  • Continue building your skills
  • Apply for future openings
  • Connect with us on LinkedIn for updates

Application ID: #{{ app_id }}

We wish you the best in your career journey.

HR Team – Internship Recruitment
"""
    },
    'under_review': {
        'subject': '📋 Application Received – Under Review',
        'body': """
Dear {{ name }},

Thank you for submitting your application for the {{ role }} internship.

Your application (ID: #{{ app_id }}) has been received and is currently under review by our HR team.

You will receive an update within 5-7 business days.

Best regards,
HR Team – Internship Recruitment
"""
    },
}


def send_email(to_email: str, template_key: str, context: dict) -> dict:
    """
    Send an email using a predefined template.

    Args:
        to_email: recipient email address
        template_key: one of the TEMPLATES keys
        context: dict of template variables

    Returns:
        {'success': bool, 'message': str}
    """
    if template_key not in TEMPLATES:
        return {'success': False, 'message': f'Unknown template: {template_key}'}

    template_data = TEMPLATES[template_key]

    try:
        body = render_template_string(template_data['body'], **context)
        subject = template_data['subject']

        msg = Message(
            subject=subject,
            recipients=[to_email],
            body=body
        )
        mail.send(msg)
        return {'success': True, 'message': f'Email sent to {to_email}'}
    except Exception as e:
        current_app.logger.error(f'[Email Service] Failed to send email to {to_email}: {e}')
        return {'success': False, 'message': str(e)}


def get_template_key_for_status(status: str) -> str:
    """Map application status to email template key."""
    mapping = {
        'Incomplete':          'incomplete',
        'Duplicate':           'duplicate',
        'Shortlisted':         'shortlisted',
        'Interview Scheduled': 'interview',
        'Selected':            'selected',
        'Rejected':            'rejected',
        'Under Review':        'under_review',
    }
    return mapping.get(status, '')
