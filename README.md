# FindIt NU — Campus Lost & Found

A Flask + SQLite web application for Nile University lost-and-found reports.

## Requirements

- Python 3.10+
- pip

## Run on Windows (PowerShell)

1. Extract the ZIP file.
2. Open the extracted `FindIt_NU_English_UI` folder in VS Code or PowerShell.
3. (Recommended) Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
4. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
5. Start the web app:
   ```powershell
   python app.py
   ```
6. Open `http://127.0.0.1:5000` in your browser.

You can also run `python main.py`.

## Default administrator

- Username: `admin`
- Password: `Admin@123`

The administrator account is created automatically on first run. Change its password before using the app beyond a local demo.

## Team feature ownership

### Student 1 — Authentication & User Management

- Registration and login/logout
- PBKDF2 password hashing
- Nile University email domain validation (`@nu.edu.eg`)
- Role-based access (`student` / `admin`) and active-account checks
- Server-side session token records
- Profile editing, activity summary and account deactivation
- Files: `student1_auth/auth.py`, `student1_auth/profile.py`

### Student 2 — Item Reporting & Database Management

- Lost/found reports, category and date validation
- PNG/JPG/JPEG/WEBP image validation (5 MB maximum)
- Edit/delete reports, status updates, recovery confirmation
- Item image and category tables; resolved reports are archived through the `Resolved` lifecycle status
- Files: `student2_items/reporting.py`, `student2_items/item_management.py`

### Student 3 — Search & Data Analysis

- Keyword, category, location, type, status and date-range filters
- Sorting and search history
- Weighted matching score with category, description, location and date similarity
- Candidate match explanations in the interface
- Files: `student3_search/search.py`, `student3_search/matching.py`

### Student 4 — Claims & Administration

- Claim submission and pending-claim duplicate prevention
- Admin approval/rejection with visible admin notes
- User activation/suspension and report moderation
- Dashboard statistics and searchable admin audit log
- Files: `student4_admin/claims.py`, `student4_admin/admin.py`

## Database

SQLite database `findit_nu.db` is created automatically. Main tables include:
`users`, `sessions`, `items`, `categories`, `item_images`, `claims`,
`matches`, `search_queries`, and `admin_actions`.

Uploaded photos are stored in `uploads/`.

## Important notes

- This is an educational MVP intended for local demonstration.
- Registration currently validates the NU email domain; it does not send an email verification code. Actual mailbox verification requires an email provider/SMTP configuration.
- Matching scores are suggestions, not proof of ownership. Location similarity is text-based rather than GPS distance.
- Before deployment, set a strong random `SECRET_KEY`, disable debug mode, add CSRF protection, rate limiting, secure cookie settings, and configure real email verification.
