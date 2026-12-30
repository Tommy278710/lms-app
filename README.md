# Learning Management System API

A Flask API prototype for managing users, courses, assignments and student submissions.

## Current Scope

The API currently supports:

- Student account registration
- Login and logout using Flask sessions
- Role-restricted course creation
- Lecturer assignment creation
- Basic database models for courses, assignments and submissions
- A health endpoint for checking whether the service is running

Public registration creates student accounts only. Administrator and lecturer accounts must be created through a trusted administrative process.

## Technology

- Python
- Flask
- Flask-SQLAlchemy
- SQLite for local development
- Werkzeug password hashing
- Gunicorn for WSGI hosting

## Setup

Use Python 3.11 or a compatible supported Python version.

Create a virtual environment and install the dependencies:

```bash
python -m venv .venv
```

On Windows:

```powershell
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

On macOS or Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and replace the sample secret with a long random value. The application loads this file when it starts.

Create the database tables and provision the first administrator account:

```bash
flask --app app init-db
flask --app app create-user --role ADMIN
```

The command prompts for the account name, email and password. Use the same command with `--role LECTURER` to create lecturer accounts. Public registration creates student accounts only.

Start the development server:

```bash
flask --app app run
```

The health endpoint is available at `/health`.

## API Routes

| Method | Route | Purpose |
|---|---|---|
| POST | `/register` | Register a student account |
| POST | `/login` | Start a user session |
| POST | `/logout` | End the current session |
| POST | `/admin/add_course` | Create a course as an administrator |
| POST | `/lecturer/create_assignment` | Create an assignment for an assigned course |

Requests that create or authenticate users should send JSON.

## Security Notes

This is a learning project, not a production-ready LMS. Before public deployment, add CSRF protection or token-based authentication, database migrations, rate limiting, stronger input validation, audit logging and automated tests. Administrator and lecturer account provisioning also needs a dedicated secure workflow.

## Repository

[View source code](https://github.com/Tommy278710/lms-app)
