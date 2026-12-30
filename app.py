"""Flask API for a small learning management system."""

import functools
import os

import click
from dotenv import load_dotenv

load_dotenv()

from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config.update(
    SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///lms.db"),
    SQLALCHEMY_TRACK_MODIFICATIONS=False,
    SECRET_KEY=os.environ.get("SECRET_KEY"),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "False").lower() == "true",
)

if not app.config["SECRET_KEY"]:
    raise RuntimeError("Set SECRET_KEY before starting the application.")

db = SQLAlchemy(app)


class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    matric = db.Column(db.String(50))
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="STUDENT")

    courses = db.relationship("Course", back_populates="lecturer")
    submissions = db.relationship("Submission", back_populates="student")


class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    level = db.Column(db.String(20), nullable=False)
    lecturer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)

    lecturer = db.relationship("User", back_populates="courses")
    assignments = db.relationship(
        "Assignment",
        back_populates="course",
        cascade="all, delete-orphan"
    )


class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    question = db.Column(db.Text, nullable=False)
    rubric = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default="locked")
    deadline = db.Column(db.String(50), nullable=False)
    total_marks = db.Column(db.Integer, nullable=False)

    course = db.relationship("Course", back_populates="assignments")
    submissions = db.relationship(
        "Submission",
        back_populates="assignment",
        cascade="all, delete-orphan"
    )


class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey("assignment.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    file_path = db.Column(db.Text)
    extracted_text = db.Column(db.Text)
    score = db.Column(db.Float)
    feedback = db.Column(db.Text)

    assignment = db.relationship("Assignment", back_populates="submissions")
    student = db.relationship("User", back_populates="submissions")


def require_role(required_role):
    """Restrict an endpoint to a signed-in user with the required role."""
    def decorator(view):
        @functools.wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                return jsonify({"error": "Authentication required"}), 401

            if session.get("role") != required_role:
                return jsonify({"error": "You do not have permission to perform this action."}), 403

            return view(*args, **kwargs)

        return wrapped

    return decorator


@app.get("/health")
def health():
    return jsonify({"status": "ok"})


@app.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")
    matric = str(data.get("matric", "")).strip()

    if not name or not email or not isinstance(password, str):
        return jsonify({"error": "Name, email and password are required."}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must contain at least eight characters."}), 400

    user = User(
        name=name,
        matric=matric or None,
        email=email,
        password=generate_password_hash(password),
        role="STUDENT",
    )

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "An account with this email already exists."}), 409

    return jsonify({"message": "Account created.", "user_id": user.id}), 201


@app.post("/login")
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email or not isinstance(password, str):
        return jsonify({"error": "Email and password are required."}), 400

    user = User.query.filter_by(email=email).first()
    if user is None or not check_password_hash(user.password, password):
        return jsonify({"error": "Invalid email or password."}), 401

    session.clear()
    session["user_id"] = user.id
    session["role"] = user.role

    return jsonify({"message": "Logged in.", "role": user.role})


@app.post("/logout")
def logout():
    session.clear()
    return jsonify({"message": "Logged out."})


@app.post("/admin/add_course")
@require_role("ADMIN")
def add_course():
    data = request.get_json(silent=True) or {}
    lecturer_id = data.get("lecturer_id")
    lecturer = db.session.get(User, lecturer_id) if lecturer_id else None

    if lecturer is None or lecturer.role != "LECTURER":
        return jsonify({"error": "A valid lecturer account is required."}), 400

    required_fields = ("title", "department", "level")
    if any(not str(data.get(field, "")).strip() for field in required_fields):
        return jsonify({"error": "Title, department and level are required."}), 400

    course = Course(
        title=str(data["title"]).strip(),
        department=str(data["department"]).strip(),
        level=str(data["level"]).strip(),
        lecturer=lecturer,
    )
    db.session.add(course)
    db.session.commit()

    return jsonify({"message": "Course created.", "course_id": course.id}), 201


@app.post("/lecturer/create_assignment")
@require_role("LECTURER")
def create_assignment():
    data = request.get_json(silent=True) or {}
    course = db.session.get(Course, data.get("course_id"))

    if course is None or course.lecturer_id != session["user_id"]:
        return jsonify({"error": "Course not found or not assigned to this lecturer."}), 404

    try:
        total_marks = int(data.get("total_marks"))
    except (TypeError, ValueError):
        return jsonify({"error": "Total marks must be a positive integer."}), 400

    title = str(data.get("title", "")).strip()
    question = str(data.get("question", "")).strip()
    deadline = str(data.get("deadline", "")).strip()

    if not title or not question or not deadline or total_marks <= 0:
        return jsonify({"error": "A title, question, deadline and positive mark value are required."}), 400

    assignment = Assignment(
        course=course,
        title=title,
        question=question,
        rubric=str(data.get("rubric", "")).strip(),
        status="locked",
        deadline=deadline,
        total_marks=total_marks,
    )
    db.session.add(assignment)
    db.session.commit()

    return jsonify({"message": "Assignment created.", "assignment_id": assignment.id}), 201


@app.cli.command("create-user")
@click.option("--name", prompt=True)
@click.option("--email", prompt=True)
@click.option(
    "--role",
    type=click.Choice(["ADMIN", "LECTURER"], case_sensitive=False),
    prompt=True,
)
@click.password_option(confirmation_prompt=True)
def create_user(name, email, role, password):
    """Create an administrator or lecturer account from the command line."""
    normalized_email = email.strip().lower()

    if User.query.filter_by(email=normalized_email).first():
        raise click.ClickException("An account with this email already exists.")

    user = User(
        name=name.strip(),
        email=normalized_email,
        password=generate_password_hash(password),
        role=role.upper(),
    )
    db.session.add(user)
    db.session.commit()
    click.echo(f"{role.upper()} account created.")


@app.cli.command("init-db")
def init_db():
    """Create database tables for a new local installation."""
    db.create_all()
    print("Database tables created.")


if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "False").lower() == "true",
    )
