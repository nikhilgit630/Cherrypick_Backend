# CherryPick Backend

Backend service for **CherryPick** — a job portal platform (Naukri/LinkedIn-style) with a verified-candidate-first approach. Built with Django + Django REST Framework, backed by PostgreSQL, with identity verification via DigiLocker + Aadhaar eKYC + PAN.

This repo is the backend only. Frontend (Next.js) lives in a separate repo: `cherrypick-frontend`.

---

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Prerequisites](#prerequisites)
- [Local Setup (Windows)](#local-setup-windows)
- [Local Setup (macOS / Linux)](#local-setup-macos--linux)
- [Environment Variables](#environment-variables)
- [Running the Project](#running-the-project)
- [Onboarding Flow (Candidate Verification)](#onboarding-flow-candidate-verification)
- [API Conventions](#api-conventions)
- [Git Workflow](#git-workflow)
- [Troubleshooting](#troubleshooting)

---

## Architecture Overview

```
┌─────────────────────┐         ┌──────────────────────────────┐
│  cherrypick-frontend │  HTTP   │      cherrypick-backend        │
│   (Next.js, :3000)   │ ──────► │   (Django + DRF, :8000)        │
└─────────────────────┘         └──────────────┬───────────────┘
                                                 │
                        ┌────────────────────────┼───────────────────────┐
                        │                        │                       │
                 ┌──────▼──────┐          ┌──────▼──────┐        ┌───────▼───────┐
                 │ PostgreSQL   │          │    Redis     │        │  External APIs │
                 │ (primary DB) │          │ (OTP cache,  │        │ DigiLocker,     │
                 │   Supabase   │          │  Celery       │        │ Aadhaar eKYC,   │
                 │              │          │  broker)      │        │ PAN, SMS gateway│
                 └──────────────┘          └──────────────┘        └────────────────┘
```

- **Django + DRF** — REST API layer, all business logic
- **PostgreSQL** — primary datastore
- **Redis** — OTP storage (with TTL expiry) + Celery message broker for async tasks (emails, notifications)
- **JWT (SimpleJWT)** — stateless auth between frontend and backend
**(Completely optional not decide GCP OR Supabase)**
- **GCP Cloud Run + Cloud SQL** — production deployment target (see `docs/deployment.md` once added)
**Currently on local**

The backend is split into domain-based Django apps rather than one monolithic app — this keeps each concern (auth, identity verification, education, employment, etc.) independently testable and easier for multiple people to work on in parallel.

---

## Tech Stack

| Layer            | Choice                                   |
|-------------------|-------------------------------------------|
| Language          | Python 3.11+                              |
| Framework         | Django 5.x + Django REST Framework        |
| Database          | PostgreSQL 15                             |
| Cache / Broker    | Redis                                     |
| Auth              | JWT via `djangorestframework-simplejwt`   |
| Async tasks       | Celery                                    |
| File storage      | Local (dev) → Google Cloud Storage (prod) |
| Identity verify   | DigiLocker OAuth, Aadhaar eKYC, PAN API   |
| Deployment target | Google Cloud Run + Cloud SQL  or Supabse   |

---

## Project Structure

```
cherrypick-backend/
├── config/
│   ├── settings/
│   │   ├── base.py          # shared settings
│   │   ├── dev.py           # local dev overrides
│   │   └── prod.py          # production overrides
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── users/                # custom User model, auth, OTP, JWT
│   ├── onboarding/            # OnboardingProgress state machine
│   ├── identity/               # DigiLocker + Aadhaar + PAN verification
│   ├── education/
│   ├── employment/
│   ├── profiles/               # narrative, skills, certifications
│   └── companies/              # company/recruiter profiles (later phase)
├── requirements/
│   ├── base.txt
│   ├── dev.txt
│   └── prod.txt
├── manage.py
├── .env.example
├── .gitignore
└── README.md
```

Every app under `apps/` follows the standard Django layout: `models.py`, `serializers.py`, `views.py`, `urls.py`, `permissions.py` (where relevant), `tests.py`.

---

## Prerequisites

Install these before cloning:

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.11 or 3.12 | Check "Add to PATH" during install on Windows |
| PostgreSQL | 18.x | Remember the password you set for the `postgres` user |
| Redis | latest | Required for OTP + Celery (can defer if only doing basic CRUD work) |
| Git | latest | |
| VS Code | latest | With the Python extension installed |

---

## Local Setup (Windows)

```powershell
# 1. Clone the repo
git clone https://github.com/<org>/cherrypick-backend.git
cd cherrypick-backend

# 2. Create and activate a virtual environment
python -m venv venv
venv\Scripts\Activate.ps1
```

> If activation fails with a "running scripts is disabled" error, run this once:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```
> Then retry `venv\Scripts\Activate.ps1`.

```powershell
# 3. Install dependencies
pip install -r requirements/dev.txt

# 4. Create your local .env file
copy .env.example .env
# then open .env and fill in your local DB credentials

# 5. Create the local database (via psql or pgAdmin)
#    Open "SQL Shell (psql)" from the Start menu, then:
#    CREATE DATABASE cherrypick_dev;

# 6. Run migrations
python manage.py migrate

# 7. Create a superuser (for /admin access)
python manage.py createsuperuser

# 8. Run the dev server
python manage.py runserver
```

Server runs at `http://127.0.0.1:8000/`. Admin panel at `http://127.0.0.1:8000/admin/`.

**VS Code interpreter**: `Ctrl+Shift+P` → "Python: Select Interpreter" → pick the one pointing to `cherrypick-backend\venv\Scripts\python.exe`.

---

## Local Setup (macOS / Linux)

```bash
git clone https://github.com/<org>/cherrypick-backend.git
cd cherrypick-backend

python3 -m venv venv
source venv/bin/activate

pip install -r requirements/dev.txt

cp .env.example .env
# fill in your local DB credentials in .env

createdb cherrypick_dev
# or via psql: CREATE DATABASE cherrypick_dev;

python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

---

## Environment Variables

Copy `.env.example` to `.env` and fill in real values. **Never commit `.env`.**

```env
# Django
DEBUG=True
SECRET_KEY=replace-with-a-random-secret-key
DJANGO_SETTINGS_MODULE=config.settings.dev
ALLOWED_HOSTS=127.0.0.1,localhost

# Database
DB_NAME=cherrypick_dev
DB_USER=postgres
DB_PASSWORD=your-local-postgres-password
DB_HOST=localhost
DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
ACCESS_TOKEN_LIFETIME_MINUTES=15
REFRESH_TOKEN_LIFETIME_DAYS=7

# CORS — frontend origin
CORS_ALLOWED_ORIGINS=http://localhost:3000

# SMS/OTP provider (get sandbox keys from team lead)
SMS_PROVIDER_API_KEY=
SMS_PROVIDER_SENDER_ID=

# Identity verification (get sandbox keys from team lead — do NOT use prod keys locally)
DIGILOCKER_CLIENT_ID=
DIGILOCKER_CLIENT_SECRET=
DIGILOCKER_REDIRECT_URI=http://localhost:8000/api/identity/digilocker/callback/
KYC_PROVIDER_API_KEY=
```

Ask in the team channel for sandbox credentials for DigiLocker/KYC provider/SMS gateway — these are shared sandbox keys, not personal ones. Do not request or use production keys on a local machine.

---

## Running the Project

```bash
# Run dev server
python manage.py runserver

# Make migrations after model changes
python manage.py makemigrations
python manage.py migrate

# Run tests
python manage.py test

# Open Django shell
python manage.py shell

# Run Celery worker (only needed when working on async tasks / notifications)
celery -A config worker -l info
```

---

## Onboarding Flow (Candidate Verification)

This is the core, most complex module in the backend. Candidates go through 6 gated steps before their profile is submitted for verification:

1. **Basic Details** — name, email, phone + OTP verification
2. **Identity Verification** — DigiLocker OAuth, Aadhaar eKYC, PAN match, photo/face match, duplicate-Aadhaar check
3. **Education** — 10th, 12th, graduation, post-graduation (repeatable)
4. **Employment** — history, documents (offer letter / payslip / relieving letter), gap explanation
5. **Career Narrative** — summary, LinkedIn/GitHub/portfolio links, target role/work mode/notice period
6. **Skills** — technical skills with proficiency, soft skills, certifications

Progression is enforced server-side via an `OnboardingProgress` model and an `IsOnboardingStepUnlocked` permission class — the frontend should not assume it can call a later step's endpoints before earlier ones are complete.

**Step 2 (Identity Verification) is the highest-complexity module** — it involves external OAuth redirects, OTP wait states, and asynchronous match-score-based decisioning (auto-verified / manual review / rejected). If you're picking up work here, read `apps/identity/README.md` (once added) before starting, and check in with whoever owns the KYC provider integration.

A detailed API + flow reference doc was shared with the team separately (`docs/onboarding-flow.pdf`) — refer to it for the full endpoint list and state diagrams.

---

## API Conventions

- All endpoints are prefixed with `/api/`
- Auth: `Authorization: Bearer <access_token>` header (JWT)
- Standard REST verbs: `GET` (list/retrieve), `POST` (create), `PATCH` (partial update), `DELETE`
- Pagination: DRF `PageNumberPagination` on all list endpoints (`?page=`)
- Error format:
  ```json
  { "detail": "human readable message", "code": "error_code" }
  ```
- File uploads use `multipart/form-data`

---

## Git Workflow

- `main` — always deployable, protected branch
- `develop` — integration branch (if the team uses one; confirm with lead)
- Feature branches: `feature/<app-name>-<short-description>`, e.g. `feature/identity-aadhaar-otp`
- Commit messages: `<app>: <short description>` e.g. `users: add OTP resend rate limiting`
- Open a PR into `develop` (or `main`, per team convention) — do not push directly to `main`
- Run `python manage.py test` before opening a PR

---

## Troubleshooting

**`psycopg2` fails to install on Windows**
Use `psycopg2-binary` instead (already in `requirements/base.txt`). If it still fails, make sure you're on a supported Python version (3.11/3.12).

**`venv\Scripts\Activate.ps1` — script execution disabled**
Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` once, then retry.

**`django.db.utils.OperationalError: could not connect to server`**
PostgreSQL service isn't running, or credentials in `.env` don't match what you set during Postgres install. On Windows, check the "Services" app for `postgresql-x64-18` status.

**CORS errors when calling from the Next.js frontend**
Confirm `CORS_ALLOWED_ORIGINS` in `.env` includes `http://localhost:3000` and that `corsheaders` middleware is active in `config/settings/base.py`.

**OTP / identity verification not working locally**
These need sandbox API keys (DigiLocker, KYC provider, SMS gateway) — ask the team lead for shared sandbox credentials. Production credentials should never be used on a local machine.

---

## Questions

Let me know if you want to make making structural changes (new top-level apps, settings restructuring, changing the auth strategy).
