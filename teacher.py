from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, send_file
from flask_login import login_required, current_user
from auth import teacher_required
from models import db, Teacher, Student, Attendance, Marks, Rank, Interest, Certification
from datetime import datetime, date, timedelta
from sqlalchemy import func, and_, or_
import csv
import io
from utils.email_service import send_absence_notification
from werkzeug.utils import secure_filename
import os

teacher_bp = Blueprint('teacher', __name__)

def allowed_file(filename):
    """Check if file extension is allowed"""
    from config import Config
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@teacher_bp.route('/dashboard')
@teacher_required
def dashboard():
    """Teacher dashboard"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        flash('Teacher profile not found.', 'error')
        return redirect(url_for('auth.logout'))
    
    # Get statistics
    # Total students (assuming teacher teaches all students in their subjects)
    total_students = Student.query.count()
    
    # Today's classes (simplified - you can enhance this with a schedule model)
    today = date.today()
    today_attendance = Attendance.query.filter_by(date=today, teacher_id=teacher.id).count()
    
    # Pending attendance entries (attendance not marked for today)
    # This is simplified - you'd need a schedule model for accurate tracking
    
    # Recent activity
    recent_attendance = Attendance.query.filter_by(teacher_id=teacher.id)\
        .order_by(Attendance.timestamp.desc()).limit(10).all()
    
    recent_marks = Marks.query.filter_by(teacher_id=teacher.id)\
        .order_by(Marks.timestamp.desc()).limit(10).all()
    
    return render_template('teacher/dashboard.html',
                         teacher=teacher,
                         total_students=total_students,
                         today_attendance=today_attendance,
                         recent_attendance=recent_attendance,
                         recent_marks=recent_marks)

@teacher_bp.route('/attendance', methods=['GET', 'POST'])
@teacher_required
def attendance():
    """Mark attendance"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    if not teacher:
        flash('Teacher profile not found.', 'error')
        return redirect(url_for('auth.logout'))
    
    if request.method == 'POST':
        class_name = request.form.get('class_name')
        section = request.form.get('section')
        date_str = request.form.get('date')
        subject = request.form.get('subject')
        hour_number = int(request.form.get('hour_number'))
        
        # Get students for the class
        students = Student.query.filter_by(class_name=class_name, section=section).all()
        
        # Process attendance for each student
        attendance_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        absent_students = []
        
        for student in students:
            status = request.form.get(f'status_{student.id}')
            remarks = request.form.get(f'remarks_{student.id}', '')
            
            if status:
                # Check if attendance already exists
                existing = Attendance.query.filter_by(
                    student_id=student.id,
                    date=attendance_date,
                    subject=subject,
                    hour_number=hour_number
                ).first()
                
                if existing:
                    existing.status = status
                    existing.remarks = remarks
                    existing.timestamp = datetime.utcnow()
                else:
                    attendance = Attendance(
                        student_id=student.id,
                        date=attendance_date,
                        subject=subject,
                        hour_number=hour_number,
                        status=status,
                        teacher_id=teacher.id,
                        remarks=remarks
                    )
                    db.session.add(attendance)
                
                # Track absent students for notification
                if status == 'Absent':
                    absent_students.append((student, remarks))
        
        db.session.commit()
        
        # Send notifications for absent students and collect results
        notification_results = []
        for student, remarks in absent_students:
            attendance_record = Attendance.query.filter_by(
                student_id=student.id,
                date=attendance_date,
                subject=subject,
                hour_number=hour_number
            ).first()
            if attendance_record:
                result = send_absence_notification(student, attendance_record)
                notification_results.append({
                    'student': student,
                    'result': result
                })
        
        # Store notification results in session for pop-up display
        from flask import session
        session['attendance_notifications'] = [
            {
                'student_name': r['student'].name,
                'parent_email': r['student'].parent_email,
                'success': r['result']['success'],
                'error': r['result'].get('error', '')
            }
            for r in notification_results
        ]
        
        flash('Attendance marked successfully!', 'success')
        return redirect(url_for('teacher.attendance'))
    
    # GET request - show form
    # Get unique classes and sections
    classes = db.session.query(Student.class_name, Student.section)\
        .distinct().all()
    
    today = date.today()
    return render_template('teacher/attendance.html', classes=classes, teacher=teacher, today=today)

@teacher_bp.route('/clear-notifications', methods=['POST'])
@teacher_required
def clear_notifications():
    """Clear notification session data"""
    from flask import session
    session.pop('attendance_notifications', None)
    return jsonify({'success': True})

@teacher_bp.route('/attendance/get-students')
@teacher_required
def get_students():
    """Get students for a class via AJAX"""
    class_name = request.args.get('class_name')
    section = request.args.get('section')
    
    query = Student.query.filter_by(class_name=class_name)
    if section:
        query = query.filter_by(section=section)
    
    students = query.order_by(Student.roll_number).all()
    
    # Also return unique sections for the class
    all_sections = db.session.query(Student.section)\
        .filter_by(class_name=class_name).distinct().all()
    
    return jsonify({
        'students': [{
            'id': s.id,
            'name': s.name,
            'roll_number': s.roll_number,
            'section': s.section
        } for s in students],
        'sections': [s[0] for s in all_sections]
    })

@teacher_bp.route('/attendance/history')
@teacher_required
def attendance_history():
    """View attendance history"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    # Get filter parameters
    class_name = request.args.get('class_name', '')
    section = request.args.get('section', '')
    student_id = request.args.get('student_id', type=int)
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    subject = request.args.get('subject', '')
    
    # Build query
    query = Attendance.query.filter_by(teacher_id=teacher.id)
    
    if student_id:
        query = query.filter_by(student_id=student_id)
    elif class_name and section:
        student_ids = [s.id for s in Student.query.filter_by(class_name=class_name, section=section).all()]
        query = query.filter(Attendance.student_id.in_(student_ids))
    
    if start_date:
        query = query.filter(Attendance.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Attendance.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    if subject:
        query = query.filter_by(subject=subject)
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 25
    pagination = query.order_by(Attendance.date.desc(), Attendance.timestamp.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    # Get filter options
    classes = db.session.query(Student.class_name, Student.section).distinct().all()
    students = Student.query.all()
    subjects = db.session.query(Attendance.subject).distinct().all()
    
    return render_template('teacher/attendance_history.html',
                         pagination=pagination,
                         classes=classes,
                         students=students,
                         subjects=[s[0] for s in subjects],
                         teacher=teacher)

@teacher_bp.route('/attendance/export')
@teacher_required
def export_attendance():
    """Export attendance to CSV"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    # Get filter parameters (same as history)
    class_name = request.args.get('class_name', '')
    section = request.args.get('section', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    query = Attendance.query.filter_by(teacher_id=teacher.id)
    
    if class_name and section:
        student_ids = [s.id for s in Student.query.filter_by(class_name=class_name, section=section).all()]
        query = query.filter(Attendance.student_id.in_(student_ids))
    
    if start_date:
        query = query.filter(Attendance.date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Attendance.date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    records = query.order_by(Attendance.date.desc()).all()
    
    # Create CSV
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Student Name', 'Roll Number', 'Class', 'Section', 'Subject', 'Hour', 'Status', 'Remarks'])
    
    for record in records:
        student = record.student
        writer.writerow([
            record.date,
            student.name,
            student.roll_number,
            student.class_name,
            student.section,
            record.subject,
            record.hour_number,
            record.status,
            record.remarks or ''
        ])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'attendance_{datetime.now().strftime("%Y%m%d")}.csv'
    )

@teacher_bp.route('/marks/entry', methods=['GET', 'POST'])
@teacher_required
def marks_entry():
    """Enter marks"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        exam_type = request.form.get('exam_type')
        class_name = request.form.get('class_name')
        section = request.form.get('section')
        subject = request.form.get('subject')
        exam_date_str = request.form.get('exam_date')
        max_marks = float(request.form.get('max_marks'))
        
        exam_date = datetime.strptime(exam_date_str, '%Y-%m-%d').date()
        
        # Get students
        students = Student.query.filter_by(class_name=class_name, section=section).all()
        
        # Process marks for each student
        for student in students:
            obtained_marks_str = request.form.get(f'marks_{student.id}')
            if obtained_marks_str:
                try:
                    obtained_marks = float(obtained_marks_str)
                    if obtained_marks > max_marks:
                        flash(f'Marks for {student.name} exceed maximum marks.', 'error')
                        continue
                    
                    # Check if marks already exist
                    existing = Marks.query.filter_by(
                        student_id=student.id,
                        exam_type=exam_type,
                        subject=subject
                    ).first()
                    
                    if existing:
                        existing.obtained_marks = obtained_marks
                        existing.max_marks = max_marks
                        existing.exam_date = exam_date
                        existing.timestamp = datetime.utcnow()
                    else:
                        marks = Marks(
                            student_id=student.id,
                            subject=subject,
                            exam_type=exam_type,
                            max_marks=max_marks,
                            obtained_marks=obtained_marks,
                            exam_date=exam_date,
                            teacher_id=teacher.id
                        )
                        db.session.add(marks)
                except ValueError:
                    continue
        
        db.session.commit()
        flash('Marks entered successfully!', 'success')
        return redirect(url_for('teacher.marks_entry'))
    
    # GET request
    classes = db.session.query(Student.class_name, Student.section).distinct().all()
    exam_types = ['Unit Test 1', 'Unit Test 2', 'Mid-term', 'Final', 'Assignment', 'Quiz']
    
    return render_template('teacher/marks_entry.html', classes=classes, exam_types=exam_types, teacher=teacher)

@teacher_bp.route('/marks/calculate-ranks', methods=['POST'])
@teacher_required
def calculate_ranks():
    """Calculate ranks for an exam"""
    exam_type = request.form.get('exam_type')
    class_name = request.form.get('class_name')
    section = request.form.get('section')
    subject = request.form.get('subject', '')  # Empty for overall rank
    
    # Get students in class
    students = Student.query.filter_by(class_name=class_name, section=section).all()
    student_ids = [s.id for s in students]
    
    # Get marks for the exam
    query = Marks.query.filter_by(exam_type=exam_type)
    if subject:
        query = query.filter_by(subject=subject)
    query = query.filter(Marks.student_id.in_(student_ids))
    
    marks_records = query.all()
    
    # Group by student and calculate totals
    student_totals = {}
    for record in marks_records:
        if record.student_id not in student_totals:
            student_totals[record.student_id] = {'total': 0, 'max_total': 0, 'count': 0}
        student_totals[record.student_id]['total'] += record.obtained_marks
        student_totals[record.student_id]['max_total'] += record.max_marks
        student_totals[record.student_id]['count'] += 1
    
    # Calculate percentages and sort
    student_scores = []
    for student_id, data in student_totals.items():
        percentage = (data['total'] / data['max_total'] * 100) if data['max_total'] > 0 else 0
        student_scores.append({
            'student_id': student_id,
            'total': data['total'],
            'percentage': percentage
        })
    
    # Sort by total marks (descending)
    student_scores.sort(key=lambda x: x['total'], reverse=True)
    
    # Calculate class average
    if student_scores:
        class_average = sum(s['total'] for s in student_scores) / len(student_scores)
    else:
        class_average = 0
    
    # Assign ranks and update database
    for rank, score_data in enumerate(student_scores, start=1):
        # Delete existing rank
        Rank.query.filter_by(
            student_id=score_data['student_id'],
            exam_type=exam_type,
            subject=subject if subject else None
        ).delete()
        
        # Create new rank
        rank_record = Rank(
            student_id=score_data['student_id'],
            exam_type=exam_type,
            subject=subject if subject else None,
            rank=rank,
            total_marks=score_data['total'],
            percentage=score_data['percentage'],
            class_average=class_average
        )
        db.session.add(rank_record)
    
    db.session.commit()
    flash('Ranks calculated successfully!', 'success')
    return redirect(url_for('teacher.marks_view'))

@teacher_bp.route('/marks/view')
@teacher_required
def marks_view():
    """View marks"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    # Get filter parameters
    class_name = request.args.get('class_name', '')
    section = request.args.get('section', '')
    exam_type = request.args.get('exam_type', '')
    subject = request.args.get('subject', '')
    
    query = Marks.query.filter_by(teacher_id=teacher.id)
    
    if class_name and section:
        student_ids = [s.id for s in Student.query.filter_by(class_name=class_name, section=section).all()]
        query = query.filter(Marks.student_id.in_(student_ids))
    
    if exam_type:
        query = query.filter_by(exam_type=exam_type)
    if subject:
        query = query.filter_by(subject=subject)
    
    page = request.args.get('page', 1, type=int)
    per_page = 25
    pagination = query.order_by(Marks.exam_date.desc()).paginate(page=page, per_page=per_page, error_out=False)
    
    classes = db.session.query(Student.class_name, Student.section).distinct().all()
    exam_types = db.session.query(Marks.exam_type).distinct().all()
    subjects = db.session.query(Marks.subject).distinct().all()
    
    return render_template('teacher/marks_view.html',
                         pagination=pagination,
                         classes=classes,
                         exam_types=[e[0] for e in exam_types],
                         subjects=[s[0] for s in subjects],
                         teacher=teacher)

@teacher_bp.route('/marks/edit/<int:marks_id>', methods=['GET', 'POST'])
@teacher_required
def edit_marks(marks_id):
    """Edit marks"""
    marks = Marks.query.get_or_404(marks_id)
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    if marks.teacher_id != teacher.id:
        flash('You do not have permission to edit these marks.', 'error')
        return redirect(url_for('teacher.marks_view'))
    
    if request.method == 'POST':
        marks.obtained_marks = float(request.form.get('obtained_marks'))
        marks.max_marks = float(request.form.get('max_marks'))
        marks.exam_date = datetime.strptime(request.form.get('exam_date'), '%Y-%m-%d').date()
        marks.timestamp = datetime.utcnow()
        
        if marks.obtained_marks > marks.max_marks:
            flash('Obtained marks cannot exceed maximum marks.', 'error')
            return render_template('teacher/edit_marks.html', marks=marks)
        
        db.session.commit()
        flash('Marks updated successfully!', 'success')
        return redirect(url_for('teacher.marks_view'))
    
    return render_template('teacher/edit_marks.html', marks=marks)

@teacher_bp.route('/students')
@teacher_required
def students():
    """List all students"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    # Search and filter
    search = request.args.get('search', '')
    class_name = request.args.get('class_name', '')
    section = request.args.get('section', '')
    
    query = Student.query
    
    if search:
        query = query.filter(or_(
            Student.name.ilike(f'%{search}%'),
            Student.roll_number.ilike(f'%{search}%')
        ))
    
    if class_name:
        query = query.filter_by(class_name=class_name)
    if section:
        query = query.filter_by(section=section)
    
    page = request.args.get('page', 1, type=int)
    per_page = 25
    pagination = query.order_by(Student.class_name, Student.section, Student.roll_number)\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    classes = db.session.query(Student.class_name, Student.section).distinct().all()
    
    return render_template('teacher/students.html',
                         pagination=pagination,
                         classes=classes,
                         teacher=teacher)

@teacher_bp.route('/student/<int:student_id>/profile')
@teacher_required
def student_profile(student_id):
    """View student profile"""
    student = Student.query.get_or_404(student_id)
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    
    # Calculate attendance summary
    total_attendance = Attendance.query.filter_by(student_id=student.id).count()
    present_count = Attendance.query.filter_by(student_id=student.id, status='Present').count()
    absent_count = Attendance.query.filter_by(student_id=student.id, status='Absent').count()
    late_count = Attendance.query.filter_by(student_id=student.id, status='Late').count()
    
    attendance_percentage = (present_count / total_attendance * 100) if total_attendance > 0 else 0
    
    # Get marks
    marks = Marks.query.filter_by(student_id=student.id).order_by(Marks.exam_date.desc()).all()
    
    # Get ranks
    ranks = Rank.query.filter_by(student_id=student.id).order_by(Rank.calculated_at.desc()).all()
    
    # Get interests
    interests = Interest.query.filter_by(student_id=student.id).all()
    
    # Get certifications
    certifications = Certification.query.filter_by(student_id=student.id).order_by(Certification.issue_date.desc()).all()
    
    return render_template('teacher/student_profile.html',
                         student=student,
                         teacher=teacher,
                         attendance_percentage=attendance_percentage,
                         present_count=present_count,
                         absent_count=absent_count,
                         late_count=late_count,
                         marks=marks,
                         ranks=ranks,
                         interests=interests,
                         certifications=certifications)

@teacher_bp.route('/student/<int:student_id>/add-interest', methods=['POST'])
@teacher_required
def add_interest(student_id):
    """Add interest for student"""
    student = Student.query.get_or_404(student_id)
    
    interest = Interest(
        student_id=student.id,
        interest_name=request.form.get('interest_name'),
        category=request.form.get('category'),
        proficiency_level=request.form.get('proficiency_level'),
        description=request.form.get('description', '')
    )
    db.session.add(interest)
    db.session.commit()
    
    flash('Interest added successfully!', 'success')
    return redirect(url_for('teacher.student_profile', student_id=student.id))

@teacher_bp.route('/notifications/sent')
@teacher_required
def notifications_sent():
    """View all sent notifications"""
    teacher = Teacher.query.filter_by(user_id=current_user.id).first()
    from models import Notification
    
    # Get filter parameters
    class_name = request.args.get('class_name', '')
    status = request.args.get('status', '')
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    # Build query - get notifications for students in teacher's classes
    # For simplicity, we'll show all absence notifications (can be filtered by teacher's attendance records)
    query = Notification.query.filter_by(notification_type='absence')
    
    if class_name:
        student_ids = [s.id for s in Student.query.filter_by(class_name=class_name).all()]
        query = query.filter(Notification.student_id.in_(student_ids))
    
    if status:
        query = query.filter_by(sent_status=status)
    
    if start_date:
        query = query.filter(Notification.created_at >= datetime.strptime(start_date, '%Y-%m-%d'))
    if end_date:
        query = query.filter(Notification.created_at <= datetime.strptime(end_date, '%Y-%m-%d') + timedelta(days=1))
    
    # Get statistics
    total_sent = query.count()
    successful_count = Notification.query.filter_by(notification_type='absence', sent_status='sent').count()
    failed_count = Notification.query.filter_by(notification_type='absence', sent_status='failed').count()
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 25
    pagination = query.order_by(Notification.created_at.desc())\
        .paginate(page=page, per_page=per_page, error_out=False)
    
    # Get filter options
    classes = db.session.query(Student.class_name, Student.section).distinct().all()
    
    return render_template('teacher/notifications_sent.html',
                         pagination=pagination,
                         classes=classes,
                         total_sent=total_sent,
                         successful_count=successful_count,
                         failed_count=failed_count,
                         teacher=teacher)

@teacher_bp.route('/notifications/<int:notification_id>/details')
@teacher_required
def notification_details(notification_id):
    """Get notification details (AJAX)"""
    from models import Notification
    notification = Notification.query.get_or_404(notification_id)
    
    return jsonify({
        'student_name': notification.student.name,
        'parent_email': notification.parent_email,
        'notification_type': notification.notification_type,
        'subject': notification.subject,
        'message': notification.message,
        'sent_status': notification.sent_status,
        'created_at': notification.created_at.strftime('%Y-%m-%d %H:%M:%S') if notification.created_at else '',
        'sent_at': notification.sent_at.strftime('%Y-%m-%d %H:%M:%S') if notification.sent_at else None,
        'error_message': notification.error_message
    })

@teacher_bp.route('/notifications/<int:notification_id>/retry', methods=['POST'])
@teacher_required
def retry_notification(notification_id):
    """Retry sending a failed notification"""
    from models import Notification
    notification = Notification.query.get_or_404(notification_id)
    
    if notification.sent_status == 'sent':
        return jsonify({'success': False, 'error': 'Notification already sent'})
    
    # Get attendance record
    if notification.attendance_id:
        attendance = Attendance.query.get(notification.attendance_id)
        if attendance:
            result = send_absence_notification(notification.student, attendance)
            if result['success']:
                notification.sent_status = 'sent'
                notification.sent_at = datetime.utcnow()
                notification.error_message = None
                notification.retry_count += 1
                notification.last_retry_at = datetime.utcnow()
                db.session.commit()
                return jsonify({'success': True})
            else:
                notification.retry_count += 1
                notification.last_retry_at = datetime.utcnow()
                notification.error_message = result.get('error', 'Unknown error')
                db.session.commit()
                return jsonify({'success': False, 'error': result.get('error', 'Failed to send')})
    
    return jsonify({'success': False, 'error': 'Attendance record not found'})

@teacher_bp.route('/student/<int:student_id>/add-certification', methods=['POST'])
@teacher_required
def add_certification(student_id):
    """Add certification for student"""
    student = Student.query.get_or_404(student_id)
    
    # Handle file upload
    certificate_file = request.files.get('certificate_file')
    certificate_url = None
    
    if certificate_file and certificate_file.filename and allowed_file(certificate_file.filename):
        filename = secure_filename(f"{student.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{certificate_file.filename}")
        from flask import current_app
        upload_path = os.path.join(current_app.config['UPLOAD_FOLDER'], 'certificates', filename)
        certificate_file.save(upload_path)
        certificate_url = f"certificates/{filename}"
    
    issue_date_str = request.form.get('issue_date')
    expiry_date_str = request.form.get('expiry_date', '')
    
    certification = Certification(
        student_id=student.id,
        certification_name=request.form.get('certification_name'),
        issuing_authority=request.form.get('issuing_authority'),
        issue_date=datetime.strptime(issue_date_str, '%Y-%m-%d').date(),
        expiry_date=datetime.strptime(expiry_date_str, '%Y-%m-%d').date() if expiry_date_str else None,
        certificate_url=certificate_url,
        description=request.form.get('description', '')
    )
    db.session.add(certification)
    db.session.commit()
    
    flash('Certification added successfully!', 'success')
    return redirect(url_for('teacher.student_profile', student_id=student.id))

