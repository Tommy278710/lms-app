# Learning Management System API

A small Flask application that provides basic learning management functionality for administrators, lecturers and students.

## Current Functionality

The application defines data models and API routes for:

- User registration and login
- Role-based access checks
- Course creation
- Assignment creation
- Student submissions

## Technology

- Python
- Flask
- Flask-SQLAlchemy
- Werkzeug
- SQLite by default
- Gunicorn

## Setup

Create and activate a Python virtual environment, then install the dependencies:

```bash
pip install -r requirements.txt
```

Set a strong secret key before running the application:

```bash
SECRET_KEY="replace-with-a-long-random-value"
```

Start the Flask application using the entry point in the repository.

## Security Notes

This repository is an early application implementation and requires further security work before production use. In particular, configure a secure secret key, validate registration input, restrict role assignment during registration, and review authorization checks for every protected operation.

## Repository

[View source code](https://github.com/Tommy278710/lms-app)
