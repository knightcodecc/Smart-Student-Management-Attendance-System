from flask import render_template, current_app
from flask_mail import Message
from datetime import datetime
from models import Notification, db

def send_absence_notification(student, attendance_record):
    """Send absence notification email to parent and create notification record"""
    notification = None
    try:
        # Create notification record
        notification = Notification(
            student_id=student.id,
            parent_email=student.parent_email,
            notification_type='absence',
            message=f'{student.name} was marked absent for {attendance_record.subject} on {attendance_record.date.strftime("%B %d, %Y")} at hour {attendance_record.hour_number}.',
            subject=f'Absence Alert - {student.name} - {attendance_record.date.strftime("%B %d, %Y")}',
            sent_status='pending',
            attendance_id=attendance_record.id
        )
        db.session.add(notification)
        db.session.flush()
        
        # Send email
        mail = current_app.extensions.get('mail')
        if not mail:
            notification.sent_status = 'failed'
            notification.error_message = 'Mail service not configured'
            db.session.commit()
            return {'success': False, 'notification': notification, 'error': 'Mail service not configured'}
        
        msg = Message(
            subject=notification.subject,
            recipients=[student.parent_email],
            html=render_template('emails/absence_notification.html',
                               student=student,
                               attendance=attendance_record)
        )
        mail.send(msg)
        
        # Update notification status
        notification.sent_status = 'sent'
        notification.sent_at = datetime.utcnow()
        db.session.commit()
        
        return {'success': True, 'notification': notification}
        
    except Exception as e:
        error_msg = str(e)
        print(f"Error sending absence notification: {error_msg}")
        
        if notification:
            notification.sent_status = 'failed'
            notification.error_message = error_msg
            notification.sent_at = datetime.utcnow()
            try:
                db.session.commit()
            except:
                db.session.rollback()
        
        return {'success': False, 'notification': notification, 'error': error_msg}

def send_marks_update(student, marks_records):
    """Send marks update notification to parent"""
    try:
        mail = current_app.extensions.get('mail')
        if not mail:
            return False
        # Group marks by exam type
        exam_types = {}
        for mark in marks_records:
            if mark.exam_type not in exam_types:
                exam_types[mark.exam_type] = []
            exam_types[mark.exam_type].append(mark)
        
        msg = Message(
            subject=f'Marks Update - {student.name}',
            recipients=[student.parent_email],
            html=render_template('emails/marks_update.html',
                               student=student,
                               exam_types=exam_types)
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending marks update: {str(e)}")
        return False

def send_low_attendance_warning(student, attendance_percentage):
    """Send low attendance warning to parent"""
    try:
        mail = current_app.extensions.get('mail')
        if not mail:
            return False
        # Get recent absences
        from models import Attendance
        recent_absences = Attendance.query.filter_by(
            student_id=student.id,
            status='Absent'
        ).order_by(Attendance.date.desc()).limit(10).all()
        
        msg = Message(
            subject=f'Low Attendance Warning - {student.name}',
            recipients=[student.parent_email],
            html=render_template('emails/low_attendance_warning.html',
                               student=student,
                               attendance_percentage=attendance_percentage,
                               recent_absences=recent_absences)
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending low attendance warning: {str(e)}")
        return False

def send_monthly_report(student, month, year):
    """Send monthly progress report to parent"""
    try:
        mail = current_app.extensions.get('mail')
        if not mail:
            return False
        from models import Attendance, Marks, Rank
        from datetime import date
        from sqlalchemy import func
        
        # Get attendance summary for the month
        start_date = date(year, month, 1)
        if month == 12:
            end_date = date(year + 1, 1, 1)
        else:
            end_date = date(year, month + 1, 1)
        
        attendance_records = Attendance.query.filter(
            Attendance.student_id == student.id,
            Attendance.date >= start_date,
            Attendance.date < end_date
        ).all()
        
        total_attendance = len(attendance_records)
        present = sum(1 for r in attendance_records if r.status == 'Present')
        attendance_percentage = (present / total_attendance * 100) if total_attendance > 0 else 0
        
        # Get marks for the month
        marks_records = Marks.query.filter(
            Marks.student_id == student.id,
            Marks.exam_date >= start_date,
            Marks.exam_date < end_date
        ).all()
        
        # Get rank changes
        ranks = Rank.query.filter_by(student_id=student.id)\
            .filter(Rank.calculated_at >= start_date)\
            .order_by(Rank.calculated_at.desc()).all()
        
        # Get month name
        month_names = ['January', 'February', 'March', 'April', 'May', 'June',
                      'July', 'August', 'September', 'October', 'November', 'December']
        month_name = month_names[month - 1] if 1 <= month <= 12 else f'Month {month}'
        
        msg = Message(
            subject=f'Monthly Progress Report - {student.name} - {month_name} {year}',
            recipients=[student.parent_email],
            html=render_template('emails/monthly_report.html',
                               student=student,
                               month=month,
                               year=year,
                               month_name=month_name,
                               attendance_percentage=attendance_percentage,
                               total_attendance=total_attendance,
                               present=present,
                               marks_records=marks_records,
                               ranks=ranks)
        )
        mail.send(msg)
        return True
    except Exception as e:
        print(f"Error sending monthly report: {str(e)}")
        return False

