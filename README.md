# Warehouse API (Django REST Framework)

Tested with Python 3.13 and Django 6.1.

## Setup

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py runserver 127.0.0.1:8000 --noreload
```

`seed_demo` is idempotent and reads these variables (use disposable values):
`EVAL_ADMIN_USERNAME`, `EVAL_ADMIN_PASSWORD`, `EVAL_AUDITOR_USERNAME`,
`EVAL_AUDITOR_PASSWORD`, `EVAL_TECHNICIAN_USERNAME`, `EVAL_TECHNICIAN_PASSWORD`.

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `SQLITE_PATH` | SQLite database file | `db.sqlite3` |
| `DJANGO_DEBUG` | `1` or `0` | `1` |
| `DJANGO_SECRET_KEY` | secret key (set in production) | dev key |
| `DJANGO_ALLOWED_HOSTS` | comma-separated hosts | `localhost,127.0.0.1` |
| `CORS_ALLOWED_ORIGINS` | comma-separated UI origins | `http://localhost:5173` |

Readiness endpoint: `GET /health/` (no authentication).