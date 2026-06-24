from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user
from functools import wraps
from models import Student, Prediction, User

parent = Blueprint('parent', __name__)


def parent_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.role != 'parent':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@parent.route('/dashboard')
@login_required
@parent_required
def dashboard():
    children = Student.query.filter_by(parent_id=current_user.id).all()

    if children:
        return redirect(url_for('parent.child_detail', id=children[0].id))

    return render_template('parent/dashboard.html', children_data=[])


@parent.route('/child/<int:id>')
@login_required
@parent_required
def child_detail(id):
    student = Student.query.get_or_404(id)

    if student.parent_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('parent.dashboard'))

    # Get latest prediction per subject
    all_preds = Prediction.query.filter_by(
        student_id=student.id
    ).order_by(Prediction.predicted_at.desc()).all()

    subjects_seen = {}
    for pred in all_preds:
        if pred.subject not in subjects_seen:
            teacher = User.query.get(pred.teacher_id)
            subjects_seen[pred.subject] = {
                'subject'     : pred.subject,
                'teacher_name': teacher.full_name if teacher else 'Unknown',
                'prediction'  : pred,
            }

    subject_sections = list(subjects_seen.values())

    return render_template('parent/child_detail.html',
                           student=student,
                           subject_sections=subject_sections,
                           selected_subject=None)


@parent.route('/child/<int:id>/subject/<string:subject>')
@login_required
@parent_required
def child_subject(id, subject):
    student = Student.query.get_or_404(id)

    if student.parent_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('parent.dashboard'))

    # Get latest prediction for this subject
    pred = Prediction.query.filter_by(
        student_id=student.id,
        subject=subject
    ).order_by(Prediction.predicted_at.desc()).first()

    if not pred:
        flash('No prediction found for this subject.', 'warning')
        return redirect(url_for('parent.child_detail', id=id))

    teacher = User.query.get(pred.teacher_id)

    subject_data = {
        'subject'     : pred.subject,
        'teacher_name': teacher.full_name if teacher else 'Unknown',
        'prediction'  : pred,
    }

    # All subjects for sidebar
    all_preds = Prediction.query.filter_by(
        student_id=student.id
    ).order_by(Prediction.predicted_at.desc()).all()

    subjects_seen = {}
    for p in all_preds:
        if p.subject not in subjects_seen:
            t = User.query.get(p.teacher_id)
            subjects_seen[p.subject] = {
                'subject'     : p.subject,
                'teacher_name': t.full_name if t else 'Unknown',
                'prediction'  : p,
            }

    subject_sections = list(subjects_seen.values())

    return render_template('parent/child_subject.html',
                           student=student,
                           subject_data=subject_data,
                           subject_sections=subject_sections,
                           selected_subject=subject)