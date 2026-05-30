# AI Posture Monitoring Portal

Web application for employee posture-risk tracking with role-based dashboards (`employee`, `admin`), SQLite persistence, and analytics.

## Key Features
- Employee baseline assessment from uploaded posture image.
- Employee posture duration logging with weekly risk trend.
- Employee interval dashboard with do/don't guidance and schedule status.
- Admin employee monitoring table with weekly risk per employee.
- Admin department analytics + weekly risk table by department.
- Department-wise posture minutes upload/update.
- Posture guidance rules management.
- Hourly message JSON upload for break-reminder templates.
- Browser notifications:
  - Admin high-risk alerts polling.
  - Employee break reminders.
  - Service worker notification display support (`static/sw.js`) for better behavior when tab is not active.

## Run
```bash
pip install -r requirements.txt
python app.py
```

Open: `http://127.0.0.1:5000`

Demo accounts:
- Employee: `employee` / `demo123`
- Admin: `admin` / `demo123`

## Important Notification Note
- If browser tab is inactive but browser is open, notifications can still be shown (with permission granted).
- If browser/app is fully closed, standard polling-based web notifications will not run. Full push infrastructure is required for that.

## Core Endpoints
- Employee:
  - `POST /api/employee/baseline-assessment`
  - `POST /api/employee/posture-log`
  - `GET /api/employee/dashboard-plan`
  - `GET /api/employee/interval-info`
  - `GET /api/employee/break-reminder`
  - `POST /api/employee/shift-settings`
- Admin:
  - `GET /api/admin/summary`
  - `GET /api/admin/employees`
  - `GET /api/admin/weekly-risk`
  - `GET /api/admin/employee-details`
  - `POST /api/admin/employee-update`
  - `POST /api/admin/department-posture-minutes/upload`
  - `POST /api/admin/department-posture-minutes/update`

## Project Layout
```text
AI_Posture/
  app.py
  posture_app/
    routes/
      api.py
      web.py
    services/
      repository.py
      baseline_workflow.py
      notification_planner.py
    db.py
  templates/
  static/
    app.js
    admin.js
    sw.js
  data/
  docs/
```
