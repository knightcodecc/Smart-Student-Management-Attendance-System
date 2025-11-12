from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, index=True)  # student, teacher, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    student = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')
    teacher = db.relationship('Teacher', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Student(db.Model):
    """Student model"""
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    roll_number = db.Column(db.String(20), unique=True, nullable=False, index=True)
    class_name = db.Column(db.String(20), nullable=False, index=True)
    section = db.Column(db.String(10), nullable=False, index=True)
    parent_email = db.Column(db.String(120), nullable=False)
    parent_phone = db.Column(db.String(20))
    date_of_birth = db.Column(db.Date)
    address = db.Column(db.Text)
    profile_picture = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    attendance_records = db.relationship('Attendance', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    marks = db.relationship('Marks', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    ranks = db.relationship('Rank', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    interests = db.relationship('Interest', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    certifications = db.relationship('Certification', backref='student', lazy='dynamic', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Student {self.name} - {self.roll_number}>'

class Teacher(db.Model):
    """Teacher model"""
    __tablename__ = 'teachers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False, index=True)
    employee_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    department = db.Column(db.String(50))
    subjects_taught = db.Column(db.Text)  # JSON string or comma-separated
    phone = db.Column(db.String(20))
    profile_picture = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    attendance_records = db.relationship('Attendance', backref='teacher', lazy='dynamic')
    marks_entered = db.relationship('Marks', backref='teacher', lazy='dynamic')
    
    def __repr__(self):
        return f'<Teacher {self.name} - {self.employee_id}>'

class Attendance(db.Model):
    """Attendance model"""
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    date = db.Column(db.Date, nullable=False, index=True)
    subject = db.Column(db.String(50), nullable=False, index=True)
    hour_number = db.Column(db.Integer, nullable=False)  # 1-8
    status = db.Column(db.String(20), nullable=False)  # Present, Absent, Late
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=False, index=True)
    remarks = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Composite index for faster queries
    __table_args__ = (
        db.Index('idx_student_date_subject', 'student_id', 'date', 'subject'),
    )
    
    def __repr__(self):
        return f'<Attendance {self.student_id} - {self.date} - {self.status}>'

class Marks(db.Model):
    """Marks model"""
    __tablename__ = 'marks'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    subject = db.Column(db.String(50), nullable=False, index=True)
    exam_type = db.Column(db.String(50), nullable=False, index=True)  # Unit Test 1, Unit Test 2, Mid-term, Final, etc.
    max_marks = db.Column(db.Float, nullable=False)
    obtained_marks = db.Column(db.Float, nullable=False)
    exam_date = db.Column(db.Date, nullable=False, index=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey('teachers.id'), nullable=False, index=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Composite index
    __table_args__ = (
        db.Index('idx_student_exam_subject', 'student_id', 'exam_type', 'subject'),
    )
    
    def __repr__(self):
        return f'<Marks {self.student_id} - {self.subject} - {self.obtained_marks}>'

class Rank(db.Model):
    """Rank model"""
    __tablename__ = 'ranks'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    exam_type = db.Column(db.String(50), nullable=False, index=True)
    subject = db.Column(db.String(50), nullable=True, index=True)  # None for overall rank
    rank = db.Column(db.Integer, nullable=False)
    total_marks = db.Column(db.Float, nullable=False)
    percentage = db.Column(db.Float, nullable=False)
    class_average = db.Column(db.Float, nullable=False)
    calculated_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    # Composite index
    __table_args__ = (
        db.Index('idx_student_exam_rank', 'student_id', 'exam_type', 'subject'),
    )
    
    def __repr__(self):
        return f'<Rank {self.student_id} - {self.exam_type} - Rank {self.rank}>'

class Interest(db.Model):
    """Interest model"""
    __tablename__ = 'interests'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    interest_name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)  # Sports, Arts, Academics, Technology, etc.
    proficiency_level = db.Column(db.String(20), nullable=False)  # Beginner, Intermediate, Advanced, Expert
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Interest {self.interest_name} - {self.student_id}>'

class Certification(db.Model):
    """Certification model"""
    __tablename__ = 'certifications'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    certification_name = db.Column(db.String(200), nullable=False)
    issuing_authority = db.Column(db.String(200), nullable=False)
    issue_date = db.Column(db.Date, nullable=False)
    expiry_date = db.Column(db.Date)
    certificate_url = db.Column(db.String(500))  # File path or URL
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Certification {self.certification_name} - {self.student_id}>'

class Notification(db.Model):
    """Notification model for tracking absence alerts and other notifications"""
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False, index=True)
    parent_email = db.Column(db.String(120), nullable=False, index=True)
    notification_type = db.Column(db.String(50), nullable=False, index=True)  # absence, marks, warning, info
    message = db.Column(db.Text, nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    sent_status = db.Column(db.String(20), nullable=False, default='pending', index=True)  # pending, sent, failed
    sent_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    read_status = db.Column(db.Boolean, default=False, index=True)
    read_at = db.Column(db.DateTime)
    error_message = db.Column(db.Text)  # Store error if email fails
    retry_count = db.Column(db.Integer, default=0)
    last_retry_at = db.Column(db.DateTime)
    
    # Additional fields for absence notifications
    attendance_id = db.Column(db.Integer, db.ForeignKey('attendance.id'), nullable=True)
    
    # Relationships
    student = db.relationship('Student', backref='notifications', lazy=True)
    attendance = db.relationship('Attendance', backref='notifications', lazy=True)
    
    def to_dict(self):
        """Convert notification to dictionary for JSON serialization"""
        return {
            'id': self.id,
            'student_id': self.student_id,
            'parent_email': self.parent_email,
            'notification_type': self.notification_type,
            'message': self.message,
            'subject': self.subject,
            'sent_status': self.sent_status,
            'sent_at': self.sent_at.isoformat() if self.sent_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'read_status': self.read_status,
            'read_at': self.read_at.isoformat() if self.read_at else None,
            'error_message': self.error_message,
            'retry_count': self.retry_count,
            'attendance_id': self.attendance_id
        }
    
    def __repr__(self):
        return f'<Notification {self.notification_type} - {self.student_id} - {self.sent_status}>'

