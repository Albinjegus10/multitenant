# Multi-Tenant Educational Platform Workflow

## User Roles & Workflow

### 1. Superuser (System Administrator)
- **Database**: Default database only
- **Access**: Full system access
- **Responsibilities**:
  - Approve/reject organization admin registrations
  - Manage subscription plans
  - Monitor all organizations
  - System-wide administration

### 2. Organization Admin
- **Registration**: Public registration → Pending approval
- **Database**: Default database (until org setup) → Tenant database (after setup)
- **Workflow**:
  1. Register on platform (stored in default DB, inactive)
  2. Wait for superuser approval
  3. After approval, login and select subscription plan
  4. Setup organization (creates tenant database)
  5. Manage organization users (trainers, students)

### 3. Trainers
- **Database**: Tenant database only
- **Access**: Added by organization admin
- **Responsibilities**:
  - Create and manage courses
  - Upload course materials and notes
  - Create tasks and assignments
  - Mark student attendance
  - Grade assignments

### 4. Students
- **Database**: Tenant database only
- **Access**: Added by organization admin or trainers
- **Responsibilities**:
  - Enroll in courses
  - Access course materials
  - Submit assignments
  - Participate in discussions

## Authentication Flow

### Multi-Database Authentication
1. **Default Database**: Superusers and pending org admins
2. **Tenant Databases**: Active organization users (admins, trainers, students)

### Login Process
1. Try authentication against default database first
2. If not found, try all active tenant databases
3. Set appropriate tenant context based on user's organization

## Database Structure

### Default Database (Master)
- Organizations
- Subscription plans
- Subscriptions
- Pending organization admins
- Superusers

### Tenant Databases (Per Organization)
- Organization-specific users (admin, trainers, students)
- Courses and course materials
- Enrollments and assignments
- Attendance records
- Discussion forums

## Key Features

### Organization Management
- Multi-tenant isolation
- Subscription-based access
- Custom branding per organization
- Usage analytics and reporting

### Course Management
- Course creation and approval workflow
- File upload and secure access
- Task and assignment management
- Automated grading for MCQ tests

### User Management
- Role-based access control
- Bulk user import/export
- User activity tracking
- Communication tools

### Attendance System
- QR code-based check-in
- Location verification
- Photo verification
- Automated reporting

## Security Features
- Tenant data isolation
- Secure file access
- Role-based permissions
- Session management
- CSRF protection