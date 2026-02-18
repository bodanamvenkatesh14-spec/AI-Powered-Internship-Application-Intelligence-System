# AI-Powered Internship Application Screening System (InternATS)

An intelligent recruitment assistant built with Python and Flask that automates internship application screening, duplicate detection, and candidate scoring.

## 🚀 Features
- **Smart Resume Parsing:** Extracts skills and details from applications.
- **AI Scoring:** Rules-based and ML-based scoring to rank candidates.
- **Duplicate Detection:** Identifies duplicate applications using fuzzy matching and email/phone checks.
- **HR Dashboard:** Analytics, charts, and application management.
- **Email Automation:** Auto-emails for incomplete applications, shortlisting, and rejection.

## 🛠️ Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

## 📦 Installation

1. **Unzip the project** (if you downloaded it as a zip).
2. **Open a terminal** inside the project folder.
3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## ▶️ How to Run

1. **Start the application:**
   ```bash
   python app.py
   ```
2. **Open your browser** and go to:
   - **Applicant Portal:** [http://localhost:5000](http://localhost:5000)
   - **HR Login:** [http://localhost:5000/hr/login](http://localhost:5000/hr/login)

## 🔑 Default Credentials

Use these credentials to log in to the HR Dashboard:

| Role | Username | Password |
|------|----------|----------|
| **Admin** | `admin` | `Admin@123` |
| **HR** | `hr` | `HR@123` |

## 📂 Project Structure
- `app.py`: Main entry point.
- `routes/`: Handles web requests (public and HR).
- `services/`: Core logic (AI, scoring, duplicate check).
- `models.py`: Database structure.
- `templates/`: HTML frontend files.
- `static/`: CSS and assets.

## 📝 Usage Guide
1. **Applicants** fill out the form at the home page.
2. **System** auto-calculates a score based on skills, CGPA, and project experience.
3. **HR** logs in to view the dashboard and shortlists candidates.
