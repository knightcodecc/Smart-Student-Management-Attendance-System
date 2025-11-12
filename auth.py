from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Student, Teacher
from werkzeug.security import check_password_hash
from functools import wraps
from datetime import datetime

auth_bp = Blueprint('auth', __name__)

def teacher_required(f):
    """Decorator to require teacher role"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'teacher' and current_user.role != 'admin':
            flash('Access denied. Teacher privileges required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def student_required(f):
    """Decorator to require student role"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'student' and current_user.role != 'admin':
            flash('Access denied. Student privileges required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator to require admin role"""
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if current_user.role != 'admin':
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login route"""
    if current_user.is_authenticated:
        # Redirect based on role
        if current_user.role == 'teacher':
            return redirect(url_for('teacher.dashboard'))
        elif current_user.role == 'student':
            return redirect(url_for('student.dashboard'))
        elif current_user.role == 'admin':
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('auth.login'))
    
    if request.method == 'POST':
        try:
            username = request.form.get('username', '').strip()
            password = request.form.get('password', '')
            remember = bool(request.form.get('remember'))
            role = request.form.get('role', '').strip()
            
            if not username or not password:
                flash('Please provide both username and password.', 'error')
                return render_template('login.html')
            
            # Find user
            user = User.query.filter_by(username=username).first()
            
            if user and user.check_password(password):
                # Check role match (only if role is provided)
                if role and user.role != role:
                    flash(f'Invalid role. Please login as {user.role}.', 'error')
                    return render_template('login.html')
                
                # Check if user is active
                if not user.is_active:
                    flash('Your account has been deactivated. Please contact administrator.', 'error')
                    return render_template('login.html')
                
                # Update last login
                try:
                    user.last_login = datetime.utcnow()
                    db.session.commit()
                except Exception as e:
                    db.session.rollback()
                    print(f"Error updating last login: {e}")
                
                # Login user
                login_user(user, remember=remember)
                
                # Redirect based on role
                flash(f'Welcome back, {user.username}!', 'success')
                if user.role == 'teacher':
                    return redirect(url_for('teacher.dashboard'))
                elif user.role == 'student':
                    return redirect(url_for('student.dashboard'))
                elif user.role == 'admin':
                    return redirect(url_for('admin.dashboard'))
            else:
                flash('Invalid username or password.', 'error')
        except Exception as e:
            print(f"Login error: {e}")
            import traceback
            traceback.print_exc()
            flash('An error occurred during login. Please try again.', 'error')
    
    return render_template('login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    """Logout route"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/register', methods=['GET', 'POST'])
@admin_required
def register():
    """Register new user (admin only)"""
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        name = request.form.get('name')
        
        # Validation
        if not all([username, email, password, role, name]):
            flash('All fields are required.', 'error')
            return render_template('register.html')
        
        # Check if username or email already exists
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'error')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already exists.', 'error')
            return render_template('register.html')
        
        # Create user
        user = User(username=username, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.flush()
        
        # Create role-specific profile
        if role == 'student':
            roll_number = request.form.get('roll_number')
            class_name = request.form.get('class_name')
            section = request.form.get('section')
            parent_email = request.form.get('parent_email')
            
            if not all([roll_number, class_name, section, parent_email]):
                db.session.rollback()
                flash('Student-specific fields are required.', 'error')
                return render_template('register.html')
            
            student = Student(
                user_id=user.id,
                name=name,
                roll_number=roll_number,
                class_name=class_name,
                section=section,
                parent_email=parent_email,
                parent_phone=request.form.get('parent_phone', '')
            )
            db.session.add(student)
        
        elif role == 'teacher':
            employee_id = request.form.get('employee_id')
            department = request.form.get('department', '')
            subjects_taught = request.form.get('subjects_taught', '')
            
            if not employee_id:
                db.session.rollback()
                flash('Employee ID is required for teachers.', 'error')
                return render_template('register.html')
            
            teacher = Teacher(
                user_id=user.id,
                name=name,
                employee_id=employee_id,
                department=department,
                subjects_taught=subjects_taught
            )
            db.session.add(teacher)
        
        db.session.commit()
        flash(f'{role.capitalize()} account created successfully!', 'success')
        return redirect(url_for('admin.users'))
    
    return render_template('register.html')

