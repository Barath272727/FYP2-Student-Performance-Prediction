from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
from extension import db

teacher_student = db.Table('teacher_student',
    db.Column('teacher_id', db.Integer, db.ForeignKey('users.id'), primary_key=True),
    db.Column('student_id', db.Integer, db.ForeignKey('students.id'), primary_key=True)
)


class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role          = db.Column(db.String(20), nullable=False)
    full_name     = db.Column(db.String(120), nullable=False)
    subject       = db.Column(db.String(50), nullable=True)
    is_active     = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    students = db.relationship('Student', secondary=teacher_student,
                               back_populates='teachers', lazy=True)

    parent_children = db.relationship('Student', backref='parent', lazy=True,
                                       foreign_keys='Student.parent_id')

    predictions = db.relationship('Prediction', backref='teacher', lazy=True,
                                   foreign_keys='Prediction.teacher_id')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Student(db.Model):
    __tablename__ = 'students'
    id         = db.Column(db.Integer, primary_key=True)
    full_name  = db.Column(db.String(120), nullable=False)
    student_id = db.Column(db.String(20), unique=True, nullable=False)
    class_name = db.Column(db.String(50), nullable=False)
    parent_id  = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    teachers = db.relationship('User', secondary=teacher_student,
                                back_populates='students', lazy=True)

    predictions = db.relationship('Prediction', backref='student', lazy=True,
                                   cascade='all, delete-orphan')


class Prediction(db.Model):
    __tablename__ = 'predictions'
    id              = db.Column(db.Integer, primary_key=True)
    student_id      = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    teacher_id      = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject         = db.Column(db.String(50), nullable=False)

    # Subject-specific features entered by each teacher
    previous_scores     = db.Column(db.Float, nullable=False)
    hours_studied       = db.Column(db.Float, nullable=False)
    attendance          = db.Column(db.Float, nullable=False)
    motivation_level    = db.Column(db.Integer, nullable=False)
    tutoring_sessions   = db.Column(db.Integer, nullable=False)
    access_to_resources = db.Column(db.Integer, nullable=False)

    predicted_score = db.Column(db.Float, nullable=False)
    predicted_grade = db.Column(db.String(5), nullable=False)
    risk_status     = db.Column(db.String(20), nullable=False)
    insight         = db.Column(db.Text)
    predicted_at    = db.Column(db.DateTime, default=datetime.utcnow)