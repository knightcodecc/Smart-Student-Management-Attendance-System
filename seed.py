"""
Seed script to populate database with sample data
Run: python seed.py
"""
from app import create_app
from models import db, User, Student, Teacher, Attendance, Marks, Rank, Interest, Certification
from datetime import date, datetime, timedelta
import random

app = create_app()

def seed_database():
    """Seed the database with sample data"""
    with app.app_context():
        # Clear existing data
        print("Clearing existing data...")
        db.drop_all()
        db.create_all()
        
        # Create admin user
        print("Creating admin user...")
        admin_user = User(username='admin', email='admin@school.com', role='admin')
        admin_user.set_password('admin123')
        db.session.add(admin_user)
        db.session.flush()
        
        # Create teachers
        print("Creating teachers...")
        teachers_data = [
            {'name': 'John Smith', 'employee_id': 'T001', 'department': 'Mathematics', 'subjects': 'Mathematics, Physics'},
            {'name': 'Sarah Johnson', 'employee_id': 'T002', 'department': 'English', 'subjects': 'English, Literature'},
            {'name': 'Michael Brown', 'employee_id': 'T003', 'department': 'Science', 'subjects': 'Chemistry, Biology'},
        ]
        
        teachers = []
        for i, t_data in enumerate(teachers_data):
            teacher_user = User(
                username=f'teacher{i+1}',
                email=f'teacher{i+1}@school.com',
                role='teacher'
            )
            teacher_user.set_password('teacher123')
            db.session.add(teacher_user)
            db.session.flush()
            
            teacher = Teacher(
                user_id=teacher_user.id,
                name=t_data['name'],
                employee_id=t_data['employee_id'],
                department=t_data['department'],
                subjects_taught=t_data['subjects']
            )
            db.session.add(teacher)
            teachers.append(teacher)
        
        db.session.flush()
        
        # Create students
        print("Creating students...")
        classes = ['10', '11', '12']
        sections = ['A', 'B', 'C']
        subjects = ['Mathematics', 'English', 'Physics', 'Chemistry', 'Biology']
        
        students = []
        for i in range(1, 21):
            class_name = random.choice(classes)
            section = random.choice(sections)
            
            student_user = User(
                username=f'student{i}',
                email=f'student{i}@school.com',
                role='student'
            )
            student_user.set_password('student123')
            db.session.add(student_user)
            db.session.flush()
            
            student = Student(
                user_id=student_user.id,
                name=f'Student {i}',
                roll_number=f'R{str(i).zfill(3)}',
                class_name=class_name,
                section=section,
                parent_email=f'parent{i}@email.com',
                parent_phone=f'9876543{i:03d}',
                date_of_birth=date(2005, random.randint(1, 12), random.randint(1, 28))
            )
            db.session.add(student)
            students.append(student)
        
        db.session.flush()
        
        # Create attendance records
        print("Creating attendance records...")
        start_date = date.today() - timedelta(days=30)
        for day in range(30):
            current_date = start_date + timedelta(days=day)
            if current_date.weekday() < 5:  # Monday to Friday
                for student in students:
                    for hour in range(1, 6):
                        subject = random.choice(subjects)
                        teacher = random.choice(teachers)
                        status = random.choices(
                            ['Present', 'Absent', 'Late'],
                            weights=[85, 10, 5]
                        )[0]
                        
                        attendance = Attendance(
                            student_id=student.id,
                            date=current_date,
                            subject=subject,
                            hour_number=hour,
                            status=status,
                            teacher_id=teacher.id,
                            remarks='' if status == 'Present' else 'Absent' if status == 'Absent' else 'Late arrival'
                        )
                        db.session.add(attendance)
        
        db.session.flush()
        
        # Create marks
        print("Creating marks...")
        exam_types = ['Unit Test 1', 'Unit Test 2', 'Mid-term', 'Final']
        for exam_type in exam_types:
            exam_date = date.today() - timedelta(days=random.randint(10, 90))
            for student in students:
                for subject in subjects[:3]:  # First 3 subjects
                    teacher = random.choice(teachers)
                    max_marks = 100
                    obtained_marks = random.randint(60, 95)
                    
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
        
        db.session.flush()
        
        # Create ranks
        print("Creating ranks...")
        for exam_type in exam_types:
            # Calculate ranks for each class
            for class_name in classes:
                class_students = [s for s in students if s.class_name == class_name]
                student_totals = []
                
                for student in class_students:
                    total = sum(m.obtained_marks for m in Marks.query.filter_by(
                        student_id=student.id,
                        exam_type=exam_type
                    ).all())
                    if total > 0:
                        student_totals.append((student.id, total))
                
                student_totals.sort(key=lambda x: x[1], reverse=True)
                class_avg = sum(t[1] for t in student_totals) / len(student_totals) if student_totals else 0
                
                for rank, (student_id, total) in enumerate(student_totals, 1):
                    rank_record = Rank(
                        student_id=student_id,
                        exam_type=exam_type,
                        subject=None,
                        rank=rank,
                        total_marks=total,
                        percentage=(total / (100 * 3) * 100),  # Assuming 3 subjects
                        class_average=class_avg
                    )
                    db.session.add(rank_record)
        
        db.session.flush()
        
        # Create interests
        print("Creating interests...")
        interests_list = [
            ('Cricket', 'Sports', 'Intermediate'),
            ('Basketball', 'Sports', 'Advanced'),
            ('Painting', 'Arts', 'Beginner'),
            ('Music', 'Arts', 'Intermediate'),
            ('Programming', 'Technology', 'Advanced'),
            ('Reading', 'Academics', 'Expert'),
        ]
        
        for student in students[:10]:  # First 10 students
            interest_data = random.choice(interests_list)
            interest = Interest(
                student_id=student.id,
                interest_name=interest_data[0],
                category=interest_data[1],
                proficiency_level=interest_data[2],
                description=f'{student.name} is interested in {interest_data[0]}'
            )
            db.session.add(interest)
        
        db.session.flush()
        
        # Create certifications
        print("Creating certifications...")
        certifications_list = [
            ('Math Olympiad', 'National Math Society'),
            ('Science Fair Winner', 'State Science Board'),
            ('Sports Championship', 'School Sports Association'),
            ('Debate Competition', 'Debate Club'),
        ]
        
        for student in students[:5]:  # First 5 students
            cert_data = random.choice(certifications_list)
            issue_date = date.today() - timedelta(days=random.randint(30, 365))
            
            certification = Certification(
                student_id=student.id,
                certification_name=cert_data[0],
                issuing_authority=cert_data[1],
                issue_date=issue_date,
                expiry_date=None,
                description=f'{student.name} received {cert_data[0]} certificate'
            )
            db.session.add(certification)
        
        # Commit all changes
        db.session.commit()
        print("\n✅ Database seeded successfully!")
        print("\nLogin credentials:")
        print("Admin: username=admin, password=admin123")
        print("Teacher: username=teacher1, password=teacher123")
        print("Student: username=student1, password=student123")

if __name__ == '__main__':
    seed_database()

