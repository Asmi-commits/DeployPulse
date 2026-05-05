# DeployPulse

Real-time application health monitor with email alerts, uptime history, and a production-ready dashboard.

🔗 **Live Demo:** [deploypulse.onrender.com](https://deploypulse.onrender.com)

---

## What it does

- Monitors 15+ endpoints at configurable intervals (default 60s)
- Sends email alerts within 90 seconds of downtime detection
- Tracks 30 days of uptime history across 6 chart types
- User accounts with profiles, notification preferences, and avatar upload
- In-app notification center with read/unread state
- REST API for programmatic access

## Tech stack

| Layer | Tech |
|-------|------|
| Backend | Python, Flask |
| Database | SQLite |
| Scheduling | APScheduler (30s polling) |
| Email | SMTP via Flask-Mail |
| Auth | Flask-Login, bcrypt, WTForms |
| Charts | Chart.js |
| Deploy | Docker, Render |

## Quick start

```bash
git clone https://github.com/Asmi-commits/DeployPulse
cd DeployPulse
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python run.py
```

Open **http://localhost:5001** — register an account and 4 demo endpoints are added automatically.

## Docker

```bash
docker compose up -d
```

## Environment variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SECRET_KEY` | Flask session secret (32+ chars) | required |
| `DATABASE_URL` | SQLite or PostgreSQL URL | `sqlite:///deploypulse.db` |
| `MAIL_USERNAME` | Gmail address for alerts | optional |
| `MAIL_PASSWORD` | Gmail app password | optional |
| `MAIL_DEFAULT_SENDER` | From address | optional |
| `SLOW_MS` | Response time threshold for slow alerts | `2000` |
| `ALERT_COOLDOWN` | Minutes between repeat alerts | `15` |

Copy `.env.example` to `.env` and fill in values.

## Running tests

```bash
pytest tests/ -v --cov=app --cov-report=term-missing
```

## Architecture

```
deploypulse/
├── app/
│   ├── blueprints/
│   │   ├── auth.py        # Register, login, logout
│   │   ├── dashboard.py   # Overview + endpoint detail
│   │   ├── endpoints.py   # Add, toggle, delete endpoints
│   │   ├── profile.py     # Profile, notifications, security tabs
│   │   └── api.py         # REST JSON API
│   ├── templates/
│   │   ├── base.html      # Sidebar, topbar, notification panel
│   │   ├── auth/          # Login, register pages
│   │   ├── dashboard/     # Overview, detail with 6 charts
│   │   └── profile/       # Tabbed settings page
│   ├── models.py          # User, Endpoint, CheckResult, AlertLog, Notification
│   ├── monitor.py         # HTTP checks with perf_counter timing
│   ├── alerting.py        # Down/up/slow alerts with cooldown
│   ├── scheduler.py       # APScheduler 30s polling job
│   └── forms.py           # WTForms with validation
├── tests/
│   └── test_app.py        # 20 tests across all modules
├── config.py
├── run.py
├── Dockerfile
└── docker-compose.yml
```

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/status` | All endpoint statuses |
| `GET` | `/api/summary` | Overall uptime summary |
| `GET` | `/api/endpoint/:id/history` | 30-day uptime history |
| `GET` | `/api/endpoint/:id/series` | Response time series |
| `POST` | `/api/endpoint/:id/check` | Trigger manual check |
| `GET` | `/api/notifications` | User notifications |

All API endpoints require authentication.

## Deployment (Render)

1. Push to GitHub
2. New Web Service → connect repo → Runtime: Docker
3. Add environment variables: `SECRET_KEY`, `DATABASE_URL`
4. Add a 1GB disk mounted at `/app/data`
5. Deploy

<img width="1440" height="900" alt="Screenshot 2026-05-04 at 12 31 10 PM" src="https://github.com/user-attachments/assets/a7f5afa1-4eb5-46f6-8bf7-601bc52d2f4f" />
<img width="1440" height="900" alt="Screenshot 2026-05-04 at 12 30 39 PM" src="https://github.com/user-attachments/assets/c08bd694-1aae-4677-9de8-d209e58ff740" />
<img width="1440" height="900" alt="Screenshot 2026-05-04 at 12 30 45 PM" src="https://github.com/user-attachments/assets/21fd76b1-a7e2-4287-bee7-dbc83df29744" />
<img width="1440" height="900" alt="Screenshot 2026-05-04 at 12 30 51 PM" src="https://github.com/user-attachments/assets/ea2a26dd-906f-44a6-b014-68d8838298d8" />
