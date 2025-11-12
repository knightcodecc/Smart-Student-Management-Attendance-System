from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import login_required, current_user
from auth import student_required
from models import db, Student, Attendance, Marks, Rank, Interest, Certification
from datetime import datetime, date, timedelta
from sqlalchemy import func, and_, or_, case
import calendar as cal_module
from werkzeug.utils import secure_filename
import os

student_bp = Blueprint('student', __name__)

def allowed_file(filename):
    """Check if file extension is allowed"""
    from config import Config
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@student_bp.route('/dashboard')
@student_required
def dashboard():
    """Student dashboard"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    if not student:
        flash('Student profile not found.', 'error')
        return redirect(url_for('auth.logout'))
    
    # Get unread absence notifications
    from models import Notification
    unread_absence_notifications = Notification.query.filter_by(
        student_id=student.id,
        notification_type='absence',
        read_status=False
    ).order_by(Notification.created_at.desc()).limit(5).all()
    
    # Calculate overall attendance percentage
    total_attendance = Attendance.query.filter_by(student_id=student.id).count()
    present_count = Attendance.query.filter_by(student_id=student.id, status='Present').count()
    attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
    
    # Get current rank (latest exam)
    latest_rank = Rank.query.filter_by(student_id=student.id)\
        .order_by(Rank.calculated_at.desc()).first()
    
    # Get recent marks
    recent_marks = Marks.query.filter_by(student_id=student.id)\
        .order_by(Marks.exam_date.desc()).limit(5).all()
    
    # Get recent certifications
    recent_certifications = Certification.query.filter_by(student_id=student.id)\
        .order_by(Certification.issue_date.desc()).limit(3).all()
    
    # Get subject-wise attendance
    subject_attendance = db.session.query(
        Attendance.subject,
        func.count(Attendance.id).label('total'),
        func.sum(case((Attendance.status == 'Present', 1), else_=0)).label('present')
    ).filter_by(student_id=student.id)\
     .group_by(Attendance.subject).all()
    
    # Get marks trend data
    marks_trend = db.session.query(
        Marks.exam_type,
        Marks.exam_date,
        func.avg(Marks.obtained_marks / Marks.max_marks * 100).label('percentage')
    ).filter_by(student_id=student.id)\
     .group_by(Marks.exam_type, Marks.exam_date)\
     .order_by(Marks.exam_date).all()
    
    # Convert notifications to dict for JSON serialization
    unread_notifications_dict = [n.to_dict() for n in unread_absence_notifications] if unread_absence_notifications else []
    
    return render_template('student/dashboard.html',
                         student=student,
                         attendance_percentage=attendance_percentage,
                         latest_rank=latest_rank,
                         recent_marks=recent_marks,
                         recent_certifications=recent_certifications,
                         subject_attendance=subject_attendance,
                         marks_trend=marks_trend,
                         unread_notifications=unread_absence_notifications,
                         unread_notifications_dict=unread_notifications_dict)

@student_bp.route('/attendance')
@student_required
def attendance():
    """View attendance"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    # Get filter parameters
    month = request.args.get('month', date.today().month, type=int)
    year = request.args.get('year', date.today().year, type=int)
    subject = request.args.get('subject', '')
    
    # Build query
    query = Attendance.query.filter_by(student_id=student.id)
    
    if subject:
        query = query.filter_by(subject=subject)
    
    # Filter by month and year
    start_date = date(year, month, 1)
    if month == 12:
        end_date = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        end_date = date(year, month + 1, 1) - timedelta(days=1)
    
    query = query.filter(and_(Attendance.date >= start_date, Attendance.date <= end_date))
    
    attendance_records = query.order_by(Attendance.date, Attendance.hour_number).all()
    
    # Create calendar data
    cal = cal_module.monthcalendar(year, month)
    attendance_dict = {}
    for record in attendance_records:
        day = record.date.day
        if day not in attendance_dict:
            attendance_dict[day] = []
        attendance_dict[day].append({
            'subject': record.subject,
            'hour': record.hour_number,
            'status': record.status,
            'remarks': record.remarks
        })
    
    # Calculate subject-wise percentages
    subject_stats = db.session.query(
        Attendance.subject,
        func.count(Attendance.id).label('total'),
        func.sum(case((Attendance.status == 'Present', 1), else_=0)).label('present'),
        func.sum(case((Attendance.status == 'Absent', 1), else_=0)).label('absent'),
        func.sum(case((Attendance.status == 'Late', 1), else_=0)).label('late')
    ).filter_by(student_id=student.id)\
     .group_by(Attendance.subject).all()
    
    subject_percentages = {}
    for stat in subject_stats:
        percentage = (stat.present / stat.total * 100) if stat.total > 0 else 0
        subject_percentages[stat.subject] = {
            'percentage': percentage,
            'present': stat.present,
            'absent': stat.absent,
            'late': stat.late,
            'total': stat.total
        }
    
    # Get all subjects
    subjects = db.session.query(Attendance.subject).filter_by(student_id=student.id).distinct().all()
    
    return render_template('student/attendance.html',
                         student=student,
                         calendar=cal,
                         attendance_dict=attendance_dict,
                         month=month,
                         year=year,
                         month_name=cal_module.month_name[month],
                         subject_percentages=subject_percentages,
                         subjects=[s[0] for s in subjects],
                         selected_subject=subject,
                         calendar_module=cal_module)

@student_bp.route('/attendance/report')
@student_required
def attendance_report():
    """Detailed attendance report"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    subject = request.args.get('subject', '')
    
    query = Attendance.query.filter_by(student_id=student.id)
    
    if start_date:
        query = query.filter(Attendance.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Attendance.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    if subject:
        query = query.filter_by(subject=subject)
    
    records = query.order_by(Attendance.date.desc()).all()
    
    # Calculate statistics
    total = len(records)
    present = sum(1 for r in records if r.status == 'Present')
    absent = sum(1 for r in records if r.status == 'Absent')
    late = sum(1 for r in records if r.status == 'Late')
    percentage = (present / total * 100) if total > 0 else 0
    
    # Get subjects
    subjects = db.session.query(Attendance.subject).filter_by(student_id=student.id).distinct().all()
    
    return render_template('student/attendance_report.html',
                         student=student,
                         records=records,
                         total=total,
                         present=present,
                         absent=absent,
                         late=late,
                         percentage=percentage,
                         subjects=[s[0] for s in subjects])

@student_bp.route('/marks')
@student_required
def marks():
    """View marks"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    exam_type = request.args.get('exam_type', '')
    subject = request.args.get('subject', '')
    
    query = Marks.query.filter_by(student_id=student.id)
    
    if exam_type:
        query = query.filter_by(exam_type=exam_type)
    if subject:
        query = query.filter_by(subject=subject)
    
    marks_records = query.order_by(Marks.exam_date.desc()).all()
    
    # Get filter options
    exam_types = db.session.query(Marks.exam_type).filter_by(student_id=student.id).distinct().all()
    subjects = db.session.query(Marks.subject).filter_by(student_id=student.id).distinct().all()
    
    return render_template('student/marks.html',
                         student=student,
                         marks=marks_records,
                         exam_types=[e[0] for e in exam_types],
                         subjects=[s[0] for s in subjects])

@student_bp.route('/ranks')
@student_required
def ranks():
    """View ranks"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    # Get all ranks
    ranks_list = Rank.query.filter_by(student_id=student.id)\
        .order_by(Rank.calculated_at.desc()).all()
    
    # Get overall and subject-wise ranks
    overall_ranks = [r for r in ranks_list if r.subject is None]
    subject_ranks = [r for r in ranks_list if r.subject is not None]
    
    # Get rank progression
    rank_progression = {}
    for rank in ranks_list:
        exam_type = rank.exam_type
        if exam_type not in rank_progression:
            rank_progression[exam_type] = []
        rank_progression[exam_type].append({
            'date': rank.calculated_at,
            'rank': rank.rank,
            'subject': rank.subject or 'Overall',
            'percentage': rank.percentage
        })
    
    # Get top 5 students in class (for latest exam)
    if overall_ranks:
        latest_exam = overall_ranks[0].exam_type
        top_students = Rank.query.filter_by(
            exam_type=latest_exam,
            subject=None
        ).order_by(Rank.rank).limit(5).all()
    else:
        top_students = []
    
    return render_template('student/ranks.html',
                         student=student,
                         overall_ranks=overall_ranks,
                         subject_ranks=subject_ranks,
                         rank_progression=rank_progression,
                         top_students=top_students)

@student_bp.route('/performance-analysis')
@student_required
def performance_analysis():
    """Performance analysis dashboard"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    # Get all marks grouped by subject
    subject_marks = db.session.query(
        Marks.subject,
        func.avg(Marks.obtained_marks / Marks.max_marks * 100).label('avg_percentage'),
        func.max(Marks.obtained_marks / Marks.max_marks * 100).label('max_percentage'),
        func.min(Marks.obtained_marks / Marks.max_marks * 100).label('min_percentage'),
        func.count(Marks.id).label('exam_count')
    ).filter_by(student_id=student.id)\
     .group_by(Marks.subject).all()
    
    # Get attendance by subject
    subject_attendance = db.session.query(
        Attendance.subject,
        func.count(Attendance.id).label('total'),
        func.sum(case((Attendance.status == 'Present', 1), else_=0)).label('present')
    ).filter_by(student_id=student.id)\
     .group_by(Attendance.subject).all()
    
    # Identify strengths and weaknesses
    strengths = []
    weaknesses = []
    
    for marks_data in subject_marks:
        if marks_data.avg_percentage >= 80:
            strengths.append(marks_data.subject)
        elif marks_data.avg_percentage < 60:
            weaknesses.append(marks_data.subject)
    
    # Get trend data
    trend_data = db.session.query(
        Marks.exam_type,
        Marks.exam_date,
        Marks.subject,
        (Marks.obtained_marks / Marks.max_marks * 100).label('percentage')
    ).filter_by(student_id=student.id)\
     .order_by(Marks.exam_date).all()
    
    return render_template('student/performance_analysis.html',
                         student=student,
                         subject_marks=subject_marks,
                         subject_attendance=subject_attendance,
                         strengths=strengths,
                         weaknesses=weaknesses,
                         trend_data=trend_data)

@student_bp.route('/profile', methods=['GET', 'POST'])
@student_required
def profile():
    """View and edit profile"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        # Update allowed fields
        student.name = request.form.get('name', student.name)
        student.parent_email = request.form.get('parent_email', student.parent_email)
        student.parent_phone = request.form.get('parent_phone', student.parent_phone)
        student.address = request.form.get('address', student.address)
        
        # Handle profile picture upload
        profile_pic = request.files.get('profile_picture')
        if profile_pic and profile_pic.filename and allowed_file(profile_pic.filename):
            filename = secure_filename(f"{student.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{profile_pic.filename}")
            from flask import current_app
            upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'profiles', filename)
            profile_pic.save(upload_path)
            student.profile_picture = f"profiles/{filename}"
        
        student.updated_at = datetime.utcnow()
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('student.profile'))
    
    # Get interests
    interests = Interest.query.filter_by(student_id=student.id).all()
    
    return render_template('student/profile.html', student=student, interests=interests)

@student_bp.route('/profile/change-password', methods=['POST'])
@student_required
def change_password():
    """Change password"""
    current_password = request.form.get('current_password')
    new_password = request.form.get('new_password')
    confirm_password = request.form.get('confirm_password')
    
    if not current_user.check_password(current_password):
        flash('Current password is incorrect.', 'error')
        return redirect(url_for('student.profile'))
    
    if new_password != confirm_password:
        flash('New passwords do not match.', 'error')
        return redirect(url_for('student.profile'))
    
    if len(new_password) < 8:
        flash('Password must be at least 8 characters long.', 'error')
        return redirect(url_for('student.profile'))
    
    current_user.set_password(new_password)
    db.session.commit()
    flash('Password changed successfully!', 'success')
    return redirect(url_for('student.profile'))

@student_bp.route('/certifications')
@student_required
def certifications():
    """View certifications"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    certifications_list = Certification.query.filter_by(student_id=student.id)\
        .order_by(Certification.issue_date.desc()).all()
    
    return render_template('student/certifications.html',
                         student=student,
                         certifications=certifications_list)

@student_bp.route('/notifications')
@student_required
def notifications():
    """View all notifications"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    from models import Notification
    
    # Get filter parameters
    notification_type = request.args.get('type', '')
    read_status = request.args.get('read', '')
    
    query = Notification.query.filter_by(student_id=student.id)
    
    if notification_type:
        query = query.filter_by(notification_type=notification_type)
    if read_status == 'unread':
        query = query.filter_by(read_status=False)
    elif read_status == 'read':
        query = query.filter_by(read_status=True)
    
    notifications_list = query.order_by(Notification.created_at.desc()).all()
    
    # Get counts
    total_count = Notification.query.filter_by(student_id=student.id).count()
    unread_count = Notification.query.filter_by(student_id=student.id, read_status=False).count()
    
    return render_template('student/notifications.html',
                         student=student,
                         notifications=notifications_list,
                         total_count=total_count,
                         unread_count=unread_count)

@student_bp.route('/notifications/unread')
@student_required
def notifications_unread_count():
    """Get unread notification count (AJAX)"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    from models import Notification
    
    count = Notification.query.filter_by(
        student_id=student.id,
        read_status=False
    ).count()
    
    return jsonify({'count': count})

@student_bp.route('/notifications/<int:notification_id>/mark-read', methods=['POST'])
@student_required
def mark_notification_read(notification_id):
    """Mark notification as read"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    from models import Notification
    
    notification = Notification.query.filter_by(
        id=notification_id,
        student_id=student.id
    ).first_or_404()
    
    notification.read_status = True
    notification.read_at = datetime.utcnow()
    db.session.commit()
    
    return jsonify({'success': True})

@student_bp.route('/interests')
@student_required
def interests():
    """View and manage interests"""
    student = Student.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        # Request to add interest (pending teacher approval)
        # For now, we'll add it directly. You can add an approval workflow later
        interest = Interest(
            student_id=student.id,
            interest_name=request.form.get('interest_name'),
            category=request.form.get('category'),
            proficiency_level=request.form.get('proficiency_level', 'Beginner'),
            description=request.form.get('description', '')
        )
        db.session.add(interest)
        db.session.commit()
        flash('Interest added successfully!', 'success')
        return redirect(url_for('student.interests'))
    
    interests_list = Interest.query.filter_by(student_id=student.id).all()
    
    return render_template('student/interests.html',
                         student=student,
                         interests=interests_list)

