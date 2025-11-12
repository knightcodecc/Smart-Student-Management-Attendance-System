# Smart Student Management & Attendance System

A comprehensive Flask-based web application for managing students, attendance, marks, and academic records.

## Features

### For Teachers
- **Dashboard**: Overview of classes, students, and recent activity
- **Attendance Management**: Mark attendance by class, subject, and hour with automatic parent notifications
- **Marks Entry**: Enter and manage student marks with bulk entry support
- **Rank Calculation**: Automatic rank calculation based on exam performance
- **Student Profiles**: View and manage comprehensive student profiles including interests and certifications

### For Students
- **Dashboard**: Personal overview with attendance percentage, current rank, and recent activity
- **Attendance View**: Calendar-based attendance view with subject-wise statistics
- **Marks & Ranks**: View marks across all exams with performance trends and rankings
- **Performance Analysis**: Detailed analytics with strengths/weaknesses identification
- **Profile Management**: Update personal information and manage interests/certifications

### For Administrators
- **User Management**: Create, edit, and manage users (students, teachers, admins)
- **Bulk User Creation**: Import users from CSV files
- **System Settings**: Configure application settings and thresholds
- **System Overview**: Dashboard with system-wide statistics

### Additional Features
- **Email Notifications**: Automatic parent notifications for absences, marks updates, and low attendance warnings
- **Reports**: Generate and export attendance and marks reports (CSV, PDF)
- **Security**: CSRF protection, role-based access control, secure password hashing
- **Responsive Design**: Modern, mobile-friendly UI with Bootstrap 5

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)

### Setup Steps

1. **Clone or download the project**
   ```bash
   cd "Smart Student Management & Attendance System"
   ```

2. **Create a virtual environment (recommended)**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   - Copy `.env.example` to `.env` (if available) or create a `.env` file
   - Update the following variables:
     ```
     SECRET_KEY=your-secret-key-here
     MAIL_SERVER=smtp.gmail.com
     MAIL_PORT=587
     MAIL_USERNAME=your-email@gmail.com
     MAIL_PASSWORD=your-app-password
     MAIL_DEFAULT_SENDER=your-email@gmail.com
     ```

5. **Initialize the database**
   ```bash
   python seed.py
   ```
   This will create the database tables and populate sample data.

6. **Run the application**
   ```bash
   python app.py
   ```

7. **Access the application**
   - Open your browser and navigate to `http://localhost:5000`
   - Login with default credentials:
     - **Admin**: username=`admin`, password=`admin123`
     - **Teacher**: username=`teacher1`, password=`teacher123`
     - **Student**: username=`student1`, password=`student123`

## Project Structure

```
Smart Student Management & Attendance System/
├── app.py                 # Main Flask application
├── config.py              # Configuration settings
├── models.py              # Database models
├── auth.py                # Authentication routes
├── teacher.py             # Teacher routes
├── student.py             # Student routes
├── admin.py               # Admin routes
├── seed.py                # Database seeding script
├── requirements.txt       # Python dependencies
├── README.md              # This file
├── templates/             # HTML templates
│   ├── base.html
│   ├── login.html
│   ├── teacher/
│   ├── student/
│   ├── admin/
│   └── emails/
├── static/                # Static files
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── main.js
│       └── charts.js
├── utils/                 # Utility functions
│   └── email_service.py
└── uploads/               # Uploaded files
    ├── certificates/
    └── profiles/
```

## Database Models

- **User**: Authentication and user management
- **Student**: Student profiles and information
- **Teacher**: Teacher profiles and information
- **Attendance**: Attendance records
- **Marks**: Exam marks and grades
- **Rank**: Student rankings
- **Interest**: Student interests and hobbies
- **Certification**: Student certifications and achievements

## API Endpoints

### Authentication
- `GET/POST /login` - User login
- `GET /logout` - User logout
- `GET/POST /register` - Register new user (admin only)

### Teacher Routes
- `GET /teacher/dashboard` - Teacher dashboard
- `GET/POST /teacher/attendance` - Mark attendance
- `GET /teacher/attendance/history` - View attendance history
- `GET /teacher/attendance/export` - Export attendance to CSV
- `GET/POST /teacher/marks/entry` - Enter marks
- `POST /teacher/marks/calculate-ranks` - Calculate ranks
- `GET /teacher/marks/view` - View marks
- `GET /teacher/students` - List students
- `GET /teacher/student/<id>/profile` - View student profile

### Student Routes
- `GET /student/dashboard` - Student dashboard
- `GET /student/attendance` - View attendance
- `GET /student/attendance/report` - Detailed attendance report
- `GET /student/marks` - View marks
- `GET /student/ranks` - View ranks
- `GET /student/performance-analysis` - Performance analysis
- `GET/POST /student/profile` - View/edit profile
- `GET /student/certifications` - View certifications
- `GET/POST /student/interests` - Manage interests

### Admin Routes
- `GET /admin/dashboard` - Admin dashboard
- `GET /admin/users` - User management
- `GET/POST /admin/users/bulk-create` - Bulk create users
- `GET/POST /admin/settings` - System settings

## Configuration

### Email Configuration
To enable email notifications, configure your email settings in `.env`:

```env
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_DEFAULT_SENDER=your-email@gmail.com
```

For Gmail, you'll need to:
1. Enable 2-factor authentication
2. Generate an App Password
3. Use the App Password in `MAIL_PASSWORD`

### File Uploads
- Maximum file size: 16MB (configurable in `config.py`)
- Allowed extensions: png, jpg, jpeg, gif, pdf, doc, docx
- Upload directory: `uploads/` (created automatically)

## Security Features

- Password hashing using Werkzeug
- CSRF protection (Flask-WTF)
- Role-based access control
- SQL injection prevention (SQLAlchemy ORM)
- XSS prevention (template escaping)
- Secure session management

## Development

### Running in Development Mode
```bash
export FLASK_ENV=development  # Linux/Mac
set FLASK_ENV=development     # Windows
python app.py
```

### Running in Production
For production deployment, use a WSGI server like Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Troubleshooting

### Database Issues
If you encounter database errors:
1. Delete `student_management.db` (if using SQLite)
2. Run `python seed.py` again

### Email Not Working
1. Verify email credentials in `.env`
2. Check if your email provider requires app passwords
3. Check firewall/network settings

### Import Errors
Make sure all dependencies are installed:
```bash
pip install -r requirements.txt
```

## Contributing

This is a complete student management system. Feel free to extend it with:
- Additional reporting features
- Mobile app integration
- Advanced analytics
- Parent portal
- SMS notifications

## License

This project is provided as-is for educational and development purposes.

## Support

For issues or questions, please check:
1. The README for common solutions
2. Flask documentation: https://flask.palletsprojects.com/
3. SQLAlchemy documentation: https://docs.sqlalchemy.org/

---

**Note**: Remember to change default passwords and secret keys before deploying to production!

