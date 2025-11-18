# Multi-Tenant Django Education Platform

A clean, standard multi-tenant Django application for educational institutions and training organizations.

## Features

### Core Multi-Tenant Functionality
- **Organization Management**: Each organization has its own isolated data
- **User Roles**: Admin, Trainer, and Student roles with appropriate permissions
- **Database Isolation**: Tenant-specific databases for data security
- **Authentication**: Role-based login and dashboard redirection

### Educational Features
- **Course Management**: Create and manage courses with enrollment
- **Trainer Profiles**: Detailed trainer information and expertise
- **Course Notes**: Upload and manage course materials (PDF, images, documents)
- **Tasks & Assignments**: Create assignments and MCQ tests
- **Events**: Schedule and manage educational events
- **Student Enrollment**: Course enrollment and progress tracking

## Installation

### Prerequisites
- Python 3.8+
- MySQL 5.7+
- pip (Python package manager)

### Setup Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd multitennanteduweb/study
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Database Configuration**
   - Create a MySQL database for the master database
   - Update database settings in `settings.py` or use environment variables:
     ```
     DB_NAME=your_database_name
     DB_USER=your_username
     DB_PASSWORD=your_password
     DB_HOST=127.0.0.1
     DB_PORT=3306
     ```

5. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Run the development server**
   ```bash
   python manage.py runserver
   ```

## Usage

### Organization Setup
1. Register as an admin user
2. Login and complete organization setup
3. Add trainers and students to your organization
4. Create courses and manage content

### User Roles

#### Admin
- Setup and manage organization
- Add/manage users (trainers and students)
- Approve courses and content
- View organization dashboard

#### Trainer
- Create and manage courses
- Upload course materials and notes
- Create assignments and tests
- Manage student enrollments

#### Student
- Browse and enroll in courses
- Access course materials
- Submit assignments and take tests
- Track learning progress

## Multi-Tenant Architecture

### Database Structure
- **Master Database**: Stores shared data (organizations, subscription plans)
- **Tenant Databases**: Organization-specific data (users, courses, enrollments)

### Key Components
- **TenantMiddleware**: Handles tenant context switching
- **TenantDatabaseRouter**: Routes queries to appropriate databases
- **MultiTenantAuthBackend**: Handles authentication with tenant context

## File Structure

```
study/
├── basic/                  # Main application
│   ├── models.py          # Database models
│   ├── views.py           # View functions
│   ├── forms.py           # Django forms
│   ├── urls.py            # URL patterns
│   ├── admin.py           # Admin configuration
│   ├── middleware.py      # Tenant middleware
│   ├── db_router.py       # Database router
│   ├── auth_backends.py   # Authentication backend
│   ├── templates/         # HTML templates
│   └── static/           # CSS, JS, images
├── study/                 # Project settings
│   ├── settings.py       # Django settings
│   ├── urls.py           # Main URL configuration
│   └── wsgi.py           # WSGI configuration
├── manage.py             # Django management script
└── requirements.txt      # Python dependencies
```

## Configuration

### Environment Variables
Create a `.env` file in the project root:

```
SECRET_KEY=your-secret-key-here
DEBUG=True
DB_NAME=multitenant_edu
DB_USER=root
DB_PASSWORD=your-password
DB_HOST=127.0.0.1
DB_PORT=3306
EMAIL_HOST=smtp.gmail.com
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password
```

### Security Settings
- Change `SECRET_KEY` in production
- Set `DEBUG=False` in production
- Configure `ALLOWED_HOSTS` for production
- Enable HTTPS settings for production deployment

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue in the repository
- Contact the development team
- Check the documentation

## Roadmap

### Planned Features
- Payment integration for course fees
- Advanced reporting and analytics
- Mobile app support
- Video streaming integration
- Advanced assessment tools
- Certificate generation

### Version History
- v1.0.0: Initial release with core multi-tenant functionality
- v1.1.0: Added course notes and task management
- v1.2.0: Enhanced user management and permissions