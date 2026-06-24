from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from extension import db
from models import User, Student, Prediction
import joblib
import numpy as np
import os

teacher = Blueprint('teacher', __name__)

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, '..', 'model')

model  = joblib.load(os.path.join(MODEL_DIR, 'final_model.pkl'))
scaler = joblib.load(os.path.join(MODEL_DIR, 'scaler.pkl'))
print("Scaler features:", scaler.n_features_in_)


def assign_grade(score):
    if score >= 80:
        return 'A'
    elif score >= 60:
        return 'B'
    elif score >= 40:
        return 'C'
    elif score >= 20:
        return 'D'
    else:
        return 'E'


def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.role != 'teacher':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@teacher.route('/dashboard')
@login_required
@teacher_required
def dashboard():
    students       = current_user.students
    total_students = len(students)
    at_risk        = 0
    predicted      = 0

    for student in students:
        my_preds = Prediction.query.filter_by(
            student_id=student.id,
            teacher_id=current_user.id
        ).order_by(Prediction.predicted_at.desc()).all()

        latest_pred = my_preds[0] if my_preds else None
        if latest_pred:
            predicted += 1
            if latest_pred.risk_status in ['At Risk', 'High Risk', 'Critical']:
                at_risk += 1

    return render_template('teacher/dashboard.html',
                           students=students,
                           total_students=total_students,
                           at_risk=at_risk,
                           predicted=predicted)


@teacher.route('/students')
@login_required
@teacher_required
def students():
    all_students   = current_user.students
    classes        = sorted(set(s.class_name for s in all_students))
    selected_class = request.args.get('class_name')

    if selected_class:
        students_list = [s for s in all_students if s.class_name == selected_class]
    else:
        students_list = all_students

    return render_template('teacher/students.html',
                           classes=classes,
                           selected_class=selected_class,
                           students=students_list)


@teacher.route('/students/add', methods=['GET', 'POST'])
@login_required
@teacher_required
def add_student():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        parent_id  = request.form.get('parent_id') or None
        existing   = Student.query.filter_by(student_id=student_id).first()

        if existing:
            if current_user not in existing.teachers:
                existing.teachers.append(current_user)
                db.session.commit()
                flash(f'Student {existing.full_name} already exists and has been linked to your account.', 'info')
            else:
                flash(f'Student {existing.full_name} is already in your list.', 'warning')
        else:
            student = Student(
                full_name  = request.form.get('full_name'),
                student_id = student_id,
                class_name = request.form.get('class_name'),
                parent_id  = int(parent_id) if parent_id else None,
            )
            student.teachers.append(current_user)
            db.session.add(student)
            db.session.commit()
            flash('Student added successfully!', 'success')

        return redirect(url_for('teacher.students'))

    parents = User.query.filter_by(role='parent', is_active=True).all()
    return render_template('teacher/add_student.html', parents=parents)


@teacher.route('/students/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@teacher_required
def edit_student(id):
    student = Student.query.get_or_404(id)

    if current_user not in student.teachers:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.students'))

    if request.method == 'POST':
        student.full_name  = request.form.get('full_name')
        student.class_name = request.form.get('class_name')
        student.parent_id  = int(request.form.get('parent_id')) if request.form.get('parent_id') else None

        db.session.commit()
        flash('Student updated successfully!', 'success')
        return redirect(url_for('teacher.students'))

    parents = User.query.filter_by(role='parent', is_active=True).all()
    return render_template('teacher/edit_student.html', student=student, parents=parents)


@teacher.route('/students/delete/<int:id>')
@login_required
@teacher_required
def delete_student(id):
    student = Student.query.get_or_404(id)

    if current_user not in student.teachers:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.students'))

    student.teachers.remove(current_user)
    db.session.commit()
    flash('Student removed from your list.', 'success')
    return redirect(url_for('teacher.students'))


@teacher.route('/students/predict/<int:id>', methods=['GET', 'POST'])
@login_required
@teacher_required
def predict(id):
    student = Student.query.get_or_404(id)

    if current_user not in student.teachers:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.students'))

    last_pred = Prediction.query.filter_by(
        student_id=student.id,
        teacher_id=current_user.id
    ).order_by(Prediction.predicted_at.desc()).first()

    if request.method == 'POST':
        try:
            previous_scores     = float(request.form.get('previous_scores'))
            hours_studied       = float(request.form.get('hours_studied'))
            attendance          = float(request.form.get('attendance'))
            motivation_level    = int(request.form.get('motivation_level'))
            tutoring_sessions   = int(request.form.get('tutoring_sessions'))
            access_to_resources = int(request.form.get('access_to_resources'))
        except ValueError:
            flash('Please enter valid numeric values.', 'danger')
            return redirect(url_for('teacher.predict', id=id))

        try:
            features = np.array([[
                previous_scores,
                hours_studied,
                attendance,
                motivation_level,
                tutoring_sessions,
                access_to_resources
            ]])

            features_scaled = scaler.transform(features)
            predicted_score = model.predict(features_scaled)[0]
            predicted_score = max(10.0, min(100.0, round(float(predicted_score), 2)))
            predicted_grade = assign_grade(predicted_score)

            if predicted_grade in ['A', 'B']:
                risk_status = 'Safe'
            elif predicted_grade == 'C':
                risk_status = 'At Risk'
            elif predicted_grade == 'D':
                risk_status = 'High Risk'
            else:
                risk_status = 'Critical'

            insights = []
            if predicted_grade in ['A', 'B']:
                insights.append('The student is performing well and on track.')
            elif predicted_grade == 'C':
                insights.append('Student shows moderate performance; targeted revision is recommended.')
            elif predicted_grade == 'D':
                insights.append('High risk identified; immediate academic intervention is strongly advised.')
            else:
                insights.append('Critical risk; student is likely to fail. Urgent intervention required.')

            if attendance < 75:
                insights.append('Low attendance is likely affecting performance.')
            if hours_studied < 10:
                insights.append('Student is spending very little time studying per week.')
            if motivation_level == 0:
                insights.append('Low motivation level detected; counselling may help.')

            prediction = Prediction(
                student_id          = student.id,
                teacher_id          = current_user.id,
                subject             = current_user.subject or 'General',
                previous_scores     = previous_scores,
                hours_studied       = hours_studied,
                attendance          = attendance,
                motivation_level    = motivation_level,
                tutoring_sessions   = tutoring_sessions,
                access_to_resources = access_to_resources,
                predicted_score     = predicted_score,
                predicted_grade     = predicted_grade,
                risk_status         = risk_status,
                insight             = ' '.join(insights)
            )
            db.session.add(prediction)
            db.session.commit()
            flash(f'Prediction complete! Grade: {predicted_grade} | Risk: {risk_status}', 'success')

        except Exception as e:
            db.session.rollback()
            flash(f'Error during prediction: {str(e)}', 'danger')

        return redirect(url_for('teacher.student_detail', id=student.id))

    return render_template('teacher/predict_form.html',
                           student=student,
                           last_pred=last_pred)


@teacher.route('/students/<int:id>')
@login_required
@teacher_required
def student_detail(id):
    student = Student.query.get_or_404(id)

    if current_user not in student.teachers:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.students'))

    predictions = Prediction.query.filter_by(
        student_id=student.id,
        teacher_id=current_user.id
    ).order_by(Prediction.predicted_at.desc()).all()

    return render_template('teacher/student_detail.html',
                           student=student,
                           predictions=predictions)


@teacher.route('/predictions/delete/<int:id>')
@login_required
@teacher_required
def delete_prediction(id):
    prediction = Prediction.query.get_or_404(id)

    if prediction.teacher_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('teacher.students'))

    student_id = prediction.student_id
    db.session.delete(prediction)
    db.session.commit()
    flash('Prediction deleted.', 'success')
    return redirect(url_for('teacher.student_detail', id=student_id))