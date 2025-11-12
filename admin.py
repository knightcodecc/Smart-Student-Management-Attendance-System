from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from auth import admin_required
from models import db, User, Student, Teacher, Attendance, Marks
from datetime import datetime
from sqlalchemy import func
import csv
import io

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Admin dashboard"""
    # System statistics
    total_students = Student.query.count()
    total_teachers = Teacher.query.count()
    total_users = User.query.count()
    
    # Recent activity
    recent_students = Student.query.order_by(Student.created_at.desc()).limit(5).all()
    recent_teachers = Teacher.query.order_by(Teacher.created_at.desc()).limit(5).all()
    
    # Attendance statistics
    today = datetime.now().date()
    today_attendance = Attendance.query.filter_by(date=today).count()
    
    # Marks statistics
    total_marks_entries = Marks.query.count()
    
    return render_template('admin/dashboard.html',
                         total_students=total_students,
                         total_teachers=total_teachers,
                         total_users=total_users,
                         today_attendance=today_attendance,
                         total_marks_entries=total_marks_entries,
                         recent_students=recent_students,
                         recent_teachers=recent_teachers)

@admin_bp.route('/users')
@admin_required
def users():
    """User management"""
    search = request.args.get('search', '')
    role = request.args.get('role', '')
    
    query = User.query
    
    if search:
        query = query.filter(
            db.or_(
                User.username.ilike(f'%{search}%'),
                User.email.ilike(f'%{search}%')
            )
        )
    
    if role:
        query = query.filter_by(role=role)
    
    page = request.args.get('page', 1, type=int)
    per_page = 25
    pagination = query.order_by(User.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('admin/users.html', pagination=pagination)

@admin_bp.route('/users/<int:user_id>/toggle-active', methods=['POST'])
@admin_required
def toggle_user_active(user_id):
    """Toggle user active status"""
    user = User.query.get_or_404(user_id)
    user.is_active = not user.is_active
    db.session.commit()
    flash(f'User {user.username} {"activated" if user.is_active else "deactivated"} successfully.', 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/<int:user_id>/reset-password', methods=['POST'])
@admin_required
def reset_password(user_id):
    """Reset user password"""
    user = User.query.get_or_404(user_id)
    new_password = request.form.get('new_password', 'password123')
    user.set_password(new_password)
    db.session.commit()
    flash(f'Password reset for {user.username}. New password: {new_password}', 'success')
    return redirect(url_for('admin.users'))

@admin_bp.route('/users/bulk-create', methods=['GET', 'POST'])
@admin_required
def bulk_create_users():
    """Bulk create users from CSV"""
    if request.method == 'POST':
        csv_file = request.files.get('csv_file')
        if not csv_file:
            flash('Please upload a CSV file.', 'error')
            return render_template('admin/bulk_create_users.html')
        
        # Read CSV
        stream = io.StringIO(csv_file.stream.read().decode("UTF8"), newline=None)
        csv_reader = csv.DictReader(stream)
        
        created = 0
        errors = []
        
        for row in csv_reader:
            try:
                # Validate required fields
                required_fields = ['username', 'email', 'password', 'role', 'name']
                if not all(field in row for field in required_fields):
                    errors.append(f"Row missing required fields: {row}")
                    continue
                
                # Check if user exists
                if User.query.filter_by(username=row['username']).first():
                    errors.append(f"Username {row['username']} already exists")
                    continue
                
                if User.query.filter_by(email=row['email']).first():
                    errors.append(f"Email {row['email']} already exists")
                    continue
                
                # Create user
                user = User(username=row['username'], email=row['email'], role=row['role'])
                user.set_password(row['password'])
                db.session.add(user)
                db.session.flush()
                
                # Create role-specific profile
                if row['role'] == 'student':
                    if not all(f in row for f in ['roll_number', 'class_name', 'section', 'parent_email']):
                        db.session.rollback()
                        errors.append(f"Student {row['username']} missing required fields")
                        continue
                    
                    student = Student(
                        user_id=user.id,
                        name=row['name'],
                        roll_number=row['roll_number'],
                        class_name=row['class_name'],
                        section=row['section'],
                        parent_email=row['parent_email'],
                        parent_phone=row.get('parent_phone', '')
                    )
                    db.session.add(student)
                
                elif row['role'] == 'teacher':
                    if 'employee_id' not in row:
                        db.session.rollback()
                        errors.append(f"Teacher {row['username']} missing employee_id")
                        continue
                    
                    teacher = Teacher(
                        user_id=user.id,
                        name=row['name'],
                        employee_id=row['employee_id'],
                        department=row.get('department', ''),
                        subjects_taught=row.get('subjects_taught', '')
                    )
                    db.session.add(teacher)
                
                db.session.commit()
                created += 1
                
            except Exception as e:
                db.session.rollback()
                errors.append(f"Error creating {row.get('username', 'unknown')}: {str(e)}")
        
        if created > 0:
            flash(f'Successfully created {created} users.', 'success')
        if errors:
            flash(f'Errors: {len(errors)} users failed to create.', 'error')
            for error in errors[:10]:  # Show first 10 errors
                flash(error, 'error')
        
        return redirect(url_for('admin.users'))
    
    return render_template('admin/bulk_create_users.html')

@admin_bp.route('/settings', methods=['GET', 'POST'])
@admin_required
def settings():
    """System settings"""
    from config import Config
    
    if request.method == 'POST':
        # Update settings (you can store these in a Settings model or config file)
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('admin.settings'))
    
    return render_template('admin/settings.html')

