# app.py - Single file Flask LMS deployment ready
from flask import Flask, request, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os
import functools

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///lms.db')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'change-this-in-production')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
with app.app_context():
    db.create_all()

# Models
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    matric = db.Column(db.String(50))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(200))
    role = db.Column(db.String(20))  # ADMIN / LECTURER / STUDENT

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    department = db.Column(db.String(100))
    level = db.Column(db.String(20))
    lecturer_id = db.Column(db.Integer)

class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    course_id = db.Column(db.Integer)
    title = db.Column(db.String(200))
    question = db.Column(db.Text)
    rubric = db.Column(db.Text)
    status = db.Column(db.String(20))  # locked/open/closed
    deadline = db.Column(db.String(50))
    total_marks = db.Column(db.Integer)

class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer)
    student_id = db.Column(db.Integer)
    file_path = db.Column(db.Text)
    extracted_text = db.Column(db.Text)
    score = db.Column(db.Float)
    feedback = db.Column(db.Text)

# Create DB on first run
with app.app_context():
    db.create_all()

# Auth decorator - fixed with @wraps
def require_role(role):
    def wrapper(func):
        @functools.wraps(func)
        def inner(*args, **kwargs):
            if session.get("role") != role:
                return jsonify({"error": "Unauthorized"}), 403
            return func(*args, **kwargs)
        return inner
    return wrapper

# Routes
@app.route("/register", methods=["POST"])
def register():
    data = request.json
    hashed_pw = generate_password_hash(data["password"])
    user = User(
        name=data["name"],
        matric=data.get("matric"),
        email=data["email"],
        password=hashed_pw,
        role=data["role"]
    )
    db.session.add(user)
    db.session.commit()
    return {"message": "User created"}

@app.route("/login", methods=["POST"])
def login():
    data = request.json
    user = User.query.filter_by(email=data["email"]).first()
    if user and check_password_hash(user.password, data["password"]):
        session["user_id"] = user.id
        session["role"] = user.role
        return {"message": "Logged in", "role": user.role, "user_id": user.id}
    return {"error": "Invalid credentials"}, 401

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return {"message": "Logged out"}

@app.route("/admin/add_course", methods=["POST"])
@require_role("ADMIN")
def add_course():
    data = request.json
    course = Course(
        title=data["title"],
        department=data["department"],
        level=data["level"],
        lecturer_id=data["lecturer_id"]
    )
    db.session.add(course)
    db.session.commit()
    return {"message": "Course added"}

@app.route("/lecturer/create_assignment", methods=["POST"])
@require_role("LECTURER")
def create_assignment():
    data = request.json
    assignment = Assignment(
        course_id=data["course_id"],
        title=data["title"],
        question=data["question"],
        rubric=data.get("rubric", "To be generated"),
        status="locked",
        deadline=data["deadline"],
        total_marks=data["total_marks"]
    )
    db.session.add(assignment)
    db.session.commit()
    return {"message": "Assignment created", "id": assignment.id}
