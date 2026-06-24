from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from functools import wraps
from extension import db
from models import User

admin = Blueprint('admin', __name__)

SUBJECTS = ['Mathematics', 'Science', 'English']


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Access denied.', 'danger')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@admin.route('/dashboard')
@login_required
@admin_required
def dashboard():
    teachers = User.query.filter_by(role='teacher').all()
    parents  = User.query.filter_by(role='parent').all()
    return render_template('admin/dashboard.html',
                           teachers=teachers,
                           parents=parents)


@admin.route('/teachers')
@login_required
@admin_required
def manage_teachers():
    teachers = User.query.filter_by(role='teacher').all()
    return render_template('admin/manage_teachers.html', teachers=teachers)


@admin.route('/teachers/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_teacher():
    if request.method == 'POST':
        username  = request.form.get('username')
        full_name = request.form.get('full_name')
        password  = request.form.get('password')
        subject   = request.form.get('subject')

        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('admin.add_teacher'))

        teacher = User(
            username  = username,
            full_name = full_name,
            role      = 'teacher',
            subject   = subject,
            is_active = True
        )
        teacher.set_password(password)
        db.session.add(teacher)
        db.session.commit()
        flash('Teacher account created successfully.', 'success')
        return redirect(url_for('admin.manage_teachers'))

    return render_template('admin/add_teacher.html', subjects=SUBJECTS)


@admin.route('/teachers/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_teacher(id):
    teacher = User.query.get_or_404(id)
    if request.method == 'POST':
        teacher.full_name = request.form.get('full_name')
        teacher.subject   = request.form.get('subject')
        teacher.is_active = request.form.get('is_active') == 'true'

        new_password = request.form.get('password')
        if new_password:
            teacher.set_password(new_password)

        db.session.commit()
        flash('Teacher account updated successfully.', 'success')
        return redirect(url_for('admin.manage_teachers'))

    return render_template('admin/edit_teacher.html', teacher=teacher, subjects=SUBJECTS)


@admin.route('/teachers/delete/<int:id>')
@login_required
@admin_required
def delete_teacher(id):
    teacher = User.query.get_or_404(id)
    db.session.delete(teacher)
    db.session.commit()
    flash('Teacher account deleted successfully.', 'success')
    return redirect(url_for('admin.manage_teachers'))


@admin.route('/parents')
@login_required
@admin_required
def manage_parents():
    parents = User.query.filter_by(role='parent').all()
    return render_template('admin/manage_parents.html', parents=parents)


@admin.route('/parents/add', methods=['GET', 'POST'])
@login_required
@admin_required
def add_parent():
    if request.method == 'POST':
        username  = request.form.get('username')
        full_name = request.form.get('full_name')
        password  = request.form.get('password')

        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return redirect(url_for('admin.add_parent'))

        parent = User(
            username  = username,
            full_name = full_name,
            role      = 'parent',
            is_active = True
        )
        parent.set_password(password)
        db.session.add(parent)
        db.session.commit()
        flash('Parent account created successfully.', 'success')
        return redirect(url_for('admin.manage_parents'))

    return render_template('admin/add_parent.html')


@admin.route('/parents/edit/<int:id>', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_parent(id):
    parent = User.query.get_or_404(id)
    if request.method == 'POST':
        parent.full_name = request.form.get('full_name')
        parent.is_active = request.form.get('is_active') == 'true'

        new_password = request.form.get('password')
        if new_password:
            parent.set_password(new_password)

        db.session.commit()
        flash('Parent account updated successfully.', 'success')
        return redirect(url_for('admin.manage_parents'))

    return render_template('admin/edit_parent.html', parent=parent)


@admin.route('/parents/delete/<int:id>')
@login_required
@admin_required
def delete_parent(id):
    parent = User.query.get_or_404(id)
    db.session.delete(parent)
    db.session.commit()
    flash('Parent account deleted successfully.', 'success')
    return redirect(url_for('admin.manage_parents'))