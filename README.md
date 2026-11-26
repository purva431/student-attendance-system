# Student Attendance Management System

A fully functional web application built with **Python + Django** following a clean FSD-style structure (project config / app separation, templates, static files, models/forms/views/urls).

## Features

- 🔐 Login/logout (Django auth)
- 👨‍🎓 Student CRUD (add, edit, delete, search, filter by class)
- 📚 Subject CRUD (with teacher assignment)
- ✅ Bulk attendance marking (date + subject + class filter, P/A/L/E statuses)
- 📋 Attendance records browser with filters
- 📊 Reports: overall %, subject-wise breakdown, per-student detail, class-wise filter
- 📈 Dashboard: today's attendance %, 7-day trend chart, class stats
- 📥 CSV export of all attendance records
- 🐍 Django admin panel at `/admin/`

## Project Structure

```
STUDENT ATTENDANCE/
├── manage.py
├── requirements.txt
├── config/                  # Django project settings
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── attendance/              # Main app
│   ├── models.py            # Student, Subject, Attendance, Summary
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── migrations/
│   └── templates/attendance/  # All HTML templates
└── static/css/style.css
```

## Setup

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Then open http://127.0.0.1:8000

### Default credentials (seeded)

- Username: `admin`
- Password: `admin123`

Demo data: 5 students, 4 subjects are pre-loaded.

## Tech Stack

- Python 3.13, Django 4.2
- SQLite database (swap `DATABASES` in `config/settings.py` for Postgres/MySQL in production)
- HTML5 + custom CSS (no frontend framework)
