# Multi-Tenant Django Application - Complete Views
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.http import JsonResponse, HttpResponse, Http404
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from .models import (User, Organization, Course, Trainer, Enrollment, Newsletter, 
                    ContactMessage, Task, MCQQuestion, TaskSubmission, MCQResponse,
                    Event, EventAttendance, CourseNote, TrainingNote, ClassSchedule,
                    StudentAttendance)
from .forms import UserRegistrationForm, OrganizationSetupForm, CourseForm, ContactForm

def admin_required(view_func):
    """Decorator to require admin role"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'admin':
            messages.error(request, 'Admin access required.')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper

def trainer_required(view_func):
    """Decorator to require trainer role"""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or request.user.role != 'trainer':
            messages.error(request, 'Trainer access required.')
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper

# Home page
def home(request):
    """Public home page"""
    from django.db import connections
    
    # Initialize default values
    stats = {'students': 0, 'courses': 0, 'events': 0, 'trainers': 0}
    featured_courses = []
    trainers = []
    org_content = {
        'hero_title': 'Learning Today, Leading Tomorrow',
        'hero_subtitle': 'Empowering learners with knowledge, skills, and opportunities for a brighter future.',
        'about_title': 'High-Quality Education with Trust',
        'about_description': 'We provide quality learning experiences with dedicated instructors to help you succeed.',
        'whatsapp_number': '',
        'whatsapp_message': 'Hello! I want to know more about your courses'
    }
    
    try:
        if request.user.is_authenticated:
            if request.user.is_superuser:
                # Superadmin sees all data across all organizations
                with connections['default'].cursor() as cursor:
                    # Get total organizations count
                    cursor.execute("SELECT COUNT(*) FROM organizations WHERE is_active = 1")
                    total_orgs = cursor.fetchone()[0]
                    
                    # Get stats from all tenant databases
                    cursor.execute("SHOW DATABASES LIKE 'multisaasedu_%'")
                    tenant_dbs = [row[0] for row in cursor.fetchall()]
                    
                    total_students = 0
                    total_courses = 0
                    total_events = 0
                    total_trainers = 0
                    
                    for db_name in tenant_dbs:
                        try:
                            cursor.execute(f"SELECT COUNT(*) FROM {db_name}.basic_user WHERE role = 'student'")
                            total_students += cursor.fetchone()[0]
                            
                            cursor.execute(f"SELECT COUNT(*) FROM {db_name}.basic_course WHERE is_active = 1")
                            total_courses += cursor.fetchone()[0]
                            
                            cursor.execute(f"SELECT COUNT(*) FROM {db_name}.basic_event WHERE is_active = 1")
                            total_events += cursor.fetchone()[0]
                            
                            cursor.execute(f"SELECT COUNT(*) FROM {db_name}.basic_trainer WHERE is_active = 1")
                            total_trainers += cursor.fetchone()[0]
                        except:
                            continue
                    
                    stats = {
                        'students': total_students,
                        'courses': total_courses,
                        'events': total_events,
                        'trainers': total_trainers
                    }
            
            elif request.user.organization_id:
                # Organization admin/user sees only their organization data
                org_id = request.user.organization_id
                
                # Get organization-specific stats
                stats = {
                    'students': User.objects.filter(organization_id=org_id, role='student').count(),
                    'courses': Course.objects.filter(trainer__user__organization_id=org_id, is_active=True).count(),
                    'events': Event.objects.filter(trainer__user__organization_id=org_id, is_active=True).count(),
                    'trainers': Trainer.objects.filter(user__organization_id=org_id, is_active=True).count()
                }
                
                # Get featured courses
                featured_courses = Course.objects.filter(
                    trainer__user__organization_id=org_id,
                    is_featured=True,
                    is_active=True
                )[:6]
                
                # Get trainers
                trainers = Trainer.objects.filter(
                    user__organization_id=org_id,
                    is_active=True
                )[:6]
    
    except Exception as e:
        # Handle any database errors gracefully
        pass
    
    context = {
        'stats': stats,
        'featured_courses': featured_courses,
        'trainers': trainers,
        'org_content': org_content,
    }
    return render(request, 'home.html', context)

# Authentication Views
class CustomLoginView(LoginView):
    """Custom login view with role-based redirection"""
    template_name = 'registration/login.html'
    
    def get_success_url(self):
        """Redirect users based on their role after login"""
        user = self.request.user
        
        # Superuser goes to superadmin dashboard
        if user.is_superuser:
            return reverse_lazy('superadmin_dashboard')
        
        # Check if user has organization
        if not user.organization_id and user.role == 'admin':
            return reverse_lazy('subscription_plans')
        
        # Redirect to appropriate dashboard
        if user.role == 'admin':
            return reverse_lazy('home')
        elif user.role == 'trainer':
            return reverse_lazy('trainer_dashboard')
        elif user.role == 'student':
            return reverse_lazy('student_dashboard')
        
        return reverse_lazy('home')

def custom_logout(request):
    """Custom logout view"""
    logout(request)
    messages.success(request, 'You have been successfully logged out.')
    return redirect('home')

# Registration and Organization Setup
def register(request):
    """User registration"""
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Registration successful! Please login.')
            return redirect('login')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'register.html', {'form': form})

@login_required
def setup_organization(request):
    """Organization setup for admin users"""
    if request.user.role != 'admin' or request.user.organization_id:
        return redirect('home')
    
    if request.method == 'POST':
        form = OrganizationSetupForm(request.POST, request.FILES)
        if form.is_valid():
            organization = form.save()
            # Update user's organization
            request.user.organization_id = organization.id
            request.user.save()
            
            messages.success(request, f'Organization "{organization.name}" created successfully!')
            return redirect('admin_dashboard')
    else:
        form = OrganizationSetupForm()
    
    return render(request, 'setup_organization.html', {'form': form})

# Dashboard Views
@login_required
def admin_dashboard(request):
    """Admin dashboard with organization-specific data"""
    if request.user.role != 'admin':
        messages.error(request, 'Access denied. Admin privileges required.')
        return redirect('home')
    
    if not request.user.organization_id:
        return redirect('home')
    
    try:
        # Get organization-specific data
        org_id = request.user.organization_id
        org_users = User.objects.filter(organization_id=org_id)
        org_courses = Course.objects.filter(trainer__user__organization_id=org_id)
        
        context = {
            'organization': request.user.organization,
            'total_users': org_users.count(),
            'total_students': org_users.filter(role='student').count(),
            'total_trainers': org_users.filter(role='trainer').count(),
            'total_courses': org_courses.count(),
            'active_courses': org_courses.filter(is_active=True).count(),
            'total_enrollments': Enrollment.objects.filter(
                course__trainer__user__organization_id=org_id, 
                is_active=True
            ).count(),
            'recent_users': org_users.order_by('-created_at')[:5],
            'recent_courses': org_courses.order_by('-created_at')[:5],
        }
    except Exception as e:
        # Handle database errors gracefully
        context = {
            'organization': None,
            'total_users': 0,
            'total_students': 0,
            'total_trainers': 0,
            'total_courses': 0,
            'active_courses': 0,
            'total_enrollments': 0,
            'recent_users': [],
            'recent_courses': [],
            'error': 'Database connection issue. Please try again later.'
        }
    
    return render(request, 'dashboards/admin_dashboard.html', context)

@login_required
def trainer_dashboard(request):
    """Trainer dashboard"""
    if request.user.role != 'trainer':
        messages.error(request, 'Access denied. Trainer privileges required.')
        return redirect('home')
    
    try:
        trainer = request.user.trainer_profile
        courses = trainer.courses.filter(is_active=True)
        
        # Get recent activities
        recent_enrollments = Enrollment.objects.filter(
            course__trainer=trainer,
            is_active=True
        ).order_by('-enrolled_date')[:5]
        
        # Get upcoming schedules
        upcoming_schedules = ClassSchedule.objects.filter(
            trainer=trainer,
            date__gte=timezone.now().date()
        ).order_by('date', 'time')[:5]
        
        context = {
            'trainer': trainer,
            'courses': courses,
            'total_courses': courses.count(),
            'total_students': sum(course.enrolled_count for course in courses),
            'recent_enrollments': recent_enrollments,
            'upcoming_schedules': upcoming_schedules,
        }
        
        return render(request, 'dashboards/trainer_dashboard.html', context)
    except Trainer.DoesNotExist:
        messages.error(request, 'Trainer profile not found.')
        return redirect('home')

@login_required
def student_dashboard(request):
    """Student dashboard"""
    if request.user.role != 'student':
        messages.error(request, 'Access denied. Student privileges required.')
        return redirect('home')
    
    enrollments = Enrollment.objects.filter(user=request.user, is_active=True)
    
    # Get recent tasks
    recent_tasks = Task.objects.filter(
        course__in=[e.course for e in enrollments],
        is_active=True
    ).order_by('-created_at')[:5]
    
    # Get upcoming events
    upcoming_events = Event.objects.filter(
        trainer__user__organization_id=request.user.organization_id,
        date__gte=timezone.now(),
        is_active=True
    ).order_by('date')[:5]
    
    context = {
        'enrollments': enrollments,
        'total_courses': enrollments.count(),
        'recent_tasks': recent_tasks,
        'upcoming_events': upcoming_events,
    }
    
    return render(request, 'dashboards/student_dashboard.html', context)

# User Management
@login_required
@admin_required
def manage_users(request):
    """Organization admin manages users"""
    if not request.user.organization_id:
        return redirect('home')
    
    org_id = request.user.organization_id
    users = User.objects.filter(
        organization_id=org_id
    ).exclude(id=request.user.id).order_by('-created_at')
    
    # Filter by role if specified
    role_filter = request.GET.get('role')
    if role_filter in ['trainer', 'student']:
        users = users.filter(role=role_filter)
    
    # Search functionality
    search = request.GET.get('search')
    if search:
        users = users.filter(
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search)
        )
    
    # Pagination
    paginator = Paginator(users, 20)
    page = request.GET.get('page')
    users = paginator.get_page(page)
    
    context = {
        'users': users,
        'role_filter': role_filter,
        'search': search,
        'total_users': User.objects.filter(organization_id=org_id).exclude(id=request.user.id).count(),
        'total_trainers': User.objects.filter(organization_id=org_id, role='trainer').count(),
        'total_students': User.objects.filter(organization_id=org_id, role='student').count(),
    }
    
    return render(request, 'manage_users.html', context)

@login_required
@admin_required
def add_user(request):
    """Add new user to organization"""
    if not request.user.organization_id:
        return redirect('home')
    
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.organization_id = request.user.organization_id
            user.save()
            
            # Create trainer profile if user is trainer
            if user.role == 'trainer':
                Trainer.objects.create(
                    user=user,
                    expertise='General',
                    bio='New trainer profile'
                )
            
            messages.success(request, f'User {user.email} added successfully!')
            return redirect('manage_users')
    else:
        form = UserRegistrationForm()
    
    return render(request, 'add_user.html', {'form': form})

@login_required
@admin_required
def toggle_user_status(request, user_id):
    """Toggle user active status"""
    user = get_object_or_404(
        User, 
        id=user_id, 
        organization_id=request.user.organization_id
    )
    
    user.is_active = not user.is_active
    user.save()
    
    status = 'activated' if user.is_active else 'deactivated'
    messages.success(request, f'User {user.email} has been {status}.')
    
    return redirect('manage_users')

# Course Management
@login_required
def course_list(request):
    """List all courses for the organization"""
    if not request.user.organization_id:
        return redirect('home')
    
    try:
        courses = Course.objects.filter(
            trainer__user__organization_id=request.user.organization_id,
            is_active=True
        )
    except:
        # Handle database errors gracefully
        courses = Course.objects.filter(is_active=True)
    
    # Filter by difficulty
    difficulty_filter = request.GET.get('difficulty')
    if difficulty_filter:
        courses = courses.filter(difficulty_level=difficulty_filter)
    
    # Search functionality
    search = request.GET.get('search')
    if search:
        courses = courses.filter(
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(trainer__user__first_name__icontains=search) |
            Q(trainer__user__last_name__icontains=search)
        )
    
    # Pagination
    paginator = Paginator(courses, 12)
    page = request.GET.get('page')
    courses = paginator.get_page(page)
    
    context = {
        'courses': courses,
        'difficulty_filter': difficulty_filter,
        'search': search,
    }
    return render(request, 'courses.html', context)

@login_required
def course_detail(request, slug):
    """Course detail view"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    is_enrolled = False
    enrollment = None
    if request.user.role == 'student':
        try:
            enrollment = Enrollment.objects.get(
                user=request.user, 
                course=course, 
                is_active=True
            )
            is_enrolled = True
        except Enrollment.DoesNotExist:
            pass
    
    # Get course tasks
    tasks = Task.objects.filter(course=course, is_active=True).order_by('order', 'created_at')
    
    # Get course notes
    notes = CourseNote.objects.filter(course=course, is_active=True).order_by('order', 'created_at')
    
    context = {
        'course': course,
        'is_enrolled': is_enrolled,
        'enrollment': enrollment,
        'tasks': tasks,
        'notes': notes,
    }
    
    return render(request, 'course_detail.html', context)

@login_required
def enroll_course(request, slug):
    """Enroll student in course"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can enroll in courses.')
        return redirect('course_detail', slug=slug)
    
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    # Check if course has available seats
    if course.remaining_seats <= 0:
        messages.error(request, 'This course is full.')
        return redirect('course_detail', slug=slug)
    
    enrollment, created = Enrollment.objects.get_or_create(
        user=request.user,
        course=course,
        defaults={'is_active': True}
    )
    
    if created:
        messages.success(request, f'Successfully enrolled in {course.title}!')
    else:
        if enrollment.is_active:
            messages.info(request, f'You are already enrolled in {course.title}.')
        else:
            enrollment.is_active = True
            enrollment.save()
            messages.success(request, f'Re-enrolled in {course.title}!')
    
    return redirect('course_detail', slug=slug)

# Course Notes Management
@login_required
def course_notes(request, slug):
    """Display course notes"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    # Check if user has access to this course
    has_access = False
    if request.user.role == 'trainer' and request.user.trainer_profile == course.trainer:
        has_access = True
    elif request.user.role == 'student':
        has_access = Enrollment.objects.filter(
            user=request.user, course=course, is_active=True
        ).exists()
    elif request.user.role == 'admin':
        has_access = True
    
    if not has_access:
        messages.error(request, 'You do not have access to this course.')
        return redirect('course_detail', slug=slug)
    
    notes = CourseNote.objects.filter(course=course, is_active=True).order_by('order', 'created_at')
    
    context = {
        'course': course,
        'notes': notes,
    }
    
    return render(request, 'course_notes.html', context)

@login_required
@trainer_required
def upload_course_note(request, slug):
    """Upload course note"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user=request.user
    )
    
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description', '')
        file = request.FILES.get('file')
        order = int(request.POST.get('order', 0))
        is_active = request.POST.get('is_active') == 'on'
        
        if title and file:
            note = CourseNote.objects.create(
                course=course,
                trainer=request.user.trainer_profile,
                title=title,
                description=description,
                file=file,
                order=order,
                is_active=is_active
            )
            
            messages.success(request, f'Course note "{title}" uploaded successfully!')
            return redirect('course_notes', slug=slug)
        else:
            messages.error(request, 'Title and file are required.')
    
    return render(request, 'upload_course_note.html', {'course': course})

@login_required
def view_course_note(request, slug, note_id):
    """View course note"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    note = get_object_or_404(CourseNote, id=note_id, course=course, is_active=True)
    
    # Check access permissions
    has_access = False
    if request.user.role == 'trainer' and request.user.trainer_profile == course.trainer:
        has_access = True
    elif request.user.role == 'student':
        has_access = Enrollment.objects.filter(
            user=request.user, course=course, is_active=True
        ).exists()
    elif request.user.role == 'admin':
        has_access = True
    
    if not has_access:
        messages.error(request, 'You do not have access to this note.')
        return redirect('course_detail', slug=slug)
    
    context = {
        'course': course,
        'note': note,
    }
    
    return render(request, 'view_course_note.html', context)

@login_required
def secure_file_view(request, slug, note_id):
    """Secure file download/view"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    note = get_object_or_404(CourseNote, id=note_id, course=course, is_active=True)
    
    # Check access permissions
    has_access = False
    if request.user.role == 'trainer' and request.user.trainer_profile == course.trainer:
        has_access = True
    elif request.user.role == 'student':
        has_access = Enrollment.objects.filter(
            user=request.user, course=course, is_active=True
        ).exists()
    elif request.user.role == 'admin':
        has_access = True
    
    if not has_access:
        raise Http404("File not found")
    
    # Serve the file
    try:
        with open(note.file.path, 'rb') as f:
            response = HttpResponse(f.read(), content_type='application/octet-stream')
            response['Content-Disposition'] = f'inline; filename="{note.file.name}"'
            return response
    except FileNotFoundError:
        raise Http404("File not found")

# Task Management
@login_required
def course_tasks(request, slug):
    """Display course tasks"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    # Check if user has access to this course
    has_access = False
    if request.user.role == 'trainer' and request.user.trainer_profile == course.trainer:
        has_access = True
    elif request.user.role == 'student':
        has_access = Enrollment.objects.filter(
            user=request.user, course=course, is_active=True
        ).exists()
    elif request.user.role == 'admin':
        has_access = True
    
    if not has_access:
        messages.error(request, 'You do not have access to this course.')
        return redirect('course_detail', slug=slug)
    
    tasks = Task.objects.filter(course=course, is_active=True).order_by('order', 'created_at')
    
    context = {
        'course': course,
        'tasks': tasks,
    }
    
    return render(request, 'course_tasks.html', context)

@login_required
def task_detail(request, course_slug, task_id):
    """Task detail and submission view"""
    course = get_object_or_404(
        Course, 
        slug=course_slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    task = get_object_or_404(Task, id=task_id, course=course, is_active=True)
    
    # Check if user has access
    has_access = False
    if request.user.role == 'student':
        has_access = Enrollment.objects.filter(
            user=request.user, course=course, is_active=True
        ).exists()
    elif request.user.role in ['trainer', 'admin']:
        has_access = True
    
    if not has_access:
        messages.error(request, 'You do not have access to this task.')
        return redirect('course_detail', slug=course_slug)
    
    # Get existing submission
    submission = None
    if request.user.role == 'student':
        try:
            submission = TaskSubmission.objects.get(user=request.user, task=task)
        except TaskSubmission.DoesNotExist:
            pass
    
    # Get MCQ questions if it's a quiz
    questions = []
    if task.task_type == 'quiz':
        questions = MCQQuestion.objects.filter(task=task).order_by('order')
    
    context = {
        'task': task,
        'course': course,
        'submission': submission,
        'questions': questions,
    }
    
    return render(request, 'task_detail.html', context)

# Events Management
@login_required
def event_list(request):
    """List events"""
    if not request.user.organization_id:
        return redirect('home')
    
    events = Event.objects.filter(
        trainer__user__organization_id=request.user.organization_id,
        is_active=True
    ).order_by('date')
    
    # Filter upcoming events
    show_past = request.GET.get('show_past')
    if not show_past:
        events = events.filter(date__gte=timezone.now())
    
    # Pagination
    paginator = Paginator(events, 12)
    page = request.GET.get('page')
    events = paginator.get_page(page)
    
    context = {
        'events': events,
        'show_past': show_past,
    }
    
    return render(request, 'events.html', context)

@login_required
def event_detail(request, slug):
    """Event detail view"""
    event = get_object_or_404(
        Event, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    is_registered = False
    if request.user.role == 'student':
        is_registered = EventAttendance.objects.filter(
            event=event, user=request.user
        ).exists()
    
    context = {
        'event': event,
        'is_registered': is_registered,
    }
    
    return render(request, 'event_detail.html', context)

@login_required
def register_event(request, slug):
    """Register for event"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can register for events.')
        return redirect('event_detail', slug=slug)
    
    event = get_object_or_404(
        Event, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    attendance, created = EventAttendance.objects.get_or_create(
        event=event,
        user=request.user,
        defaults={'status': 'registered'}
    )
    
    if created:
        messages.success(request, f'Successfully registered for {event.title}!')
    else:
        messages.info(request, f'You are already registered for {event.title}.')
    
    return redirect('event_detail', slug=slug)

# Trainer List
@login_required
def trainer_list(request):
    """List trainers"""
    if not request.user.organization_id:
        return redirect('home')
    
    try:
        trainers = Trainer.objects.filter(
            user__organization_id=request.user.organization_id,
            is_active=True
        ).order_by('user__first_name')
    except:
        # Handle database errors gracefully
        trainers = Trainer.objects.filter(is_active=True).order_by('user__first_name')
    
    # Search functionality
    search = request.GET.get('search')
    if search:
        trainers = trainers.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(expertise__icontains=search)
        )
    
    # Pagination
    paginator = Paginator(trainers, 12)
    page = request.GET.get('page')
    trainers = paginator.get_page(page)
    
    context = {
        'trainers': trainers,
        'search': search,
    }
    
    return render(request, 'trainers.html', context)

# Contact and Newsletter
def contact(request):
    """Contact page"""
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            ContactMessage.objects.create(
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                subject=form.cleaned_data['subject'],
                message=form.cleaned_data['message']
            )
            messages.success(request, 'Thank you for your message. We will get back to you soon!')
            return redirect('contact')
    else:
        form = ContactForm()
    
    return render(request, 'contact.html', {'form': form})

def newsletter_subscribe(request):
    """Newsletter subscription"""
    if request.method == 'POST':
        email = request.POST.get('email')
        if email:
            newsletter, created = Newsletter.objects.get_or_create(
                email=email,
                defaults={'is_active': True}
            )
            if created:
                messages.success(request, 'Thank you for subscribing to our newsletter!')
            else:
                messages.info(request, 'You are already subscribed to our newsletter.')
        return redirect('home')
    
    return redirect('home')

# Admin Course Management
@login_required
@admin_required
def admin_create_course(request):
    """Admin creates course"""
    if not request.user.organization_id:
        return redirect('home')
    
    if request.method == 'POST':
        try:
            # Get form data
            title = request.POST.get('title')
            description = request.POST.get('description', '')
            price = request.POST.get('price', 0)
            trainer_id = request.POST.get('trainer')
            
            if title and trainer_id:
                # Get trainer
                trainer = Trainer.objects.get(
                    id=trainer_id,
                    user__organization_id=request.user.organization_id
                )
                
                # Create course
                course = Course.objects.create(
                    title=title,
                    description=description,
                    price=float(price) if price else 0,
                    trainer=trainer,
                    is_active=True
                )
                
                messages.success(request, f'Course "{title}" created successfully!')
                return redirect('admin_dashboard')
            else:
                messages.error(request, 'Title and trainer are required.')
        except Exception as e:
            messages.error(request, f'Error creating course: {str(e)}')
    
    # Get trainers for the form
    try:
        trainers = Trainer.objects.filter(
            user__organization_id=request.user.organization_id,
            is_active=True
        )
    except:
        trainers = []
    
    context = {
        'trainers': trainers,
    }
    
    return render(request, 'admin_create_course.html', context)

# Trainer Course Management
@login_required
@trainer_required
def trainer_create_course(request):
    """Trainer creates course"""
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        if form.is_valid():
            course = form.save(commit=False)
            course.trainer = request.user.trainer_profile
            course.status = 'draft'
            course.save()
            messages.success(request, f'Course "{course.title}" created successfully!')
            return redirect('trainer_dashboard')
    else:
        form = CourseForm()
    
    return render(request, 'courses/create_course.html', {'form': form})

@login_required
@trainer_required
def trainer_edit_course(request, slug):
    """Trainer edits course"""
    course = get_object_or_404(Course, slug=slug, trainer__user=request.user)
    
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        if form.is_valid():
            form.save()
            messages.success(request, f'Course "{course.title}" updated successfully!')
            return redirect('trainer_dashboard')
    else:
        form = CourseForm(instance=course)
    
    return render(request, 'courses/create_course.html', {'form': form, 'course': course})

@login_required
@trainer_required
def trainer_submit_for_review(request, slug):
    """Trainer submits course for admin review"""
    course = get_object_or_404(Course, slug=slug, trainer__user=request.user)
    
    if course.status == 'draft':
        course.status = 'pending'
        course.save()
        messages.success(request, f'Course "{course.title}" submitted for review!')
    else:
        messages.info(request, 'Course is already submitted or approved.')
    
    return redirect('trainer_dashboard')

# Admin Course Review
@login_required
@admin_required
def admin_review_courses(request):
    """Admin reviews pending courses"""
    pending_courses = Course.objects.filter(
        trainer__user__organization_id=request.user.organization_id,
        status='pending'
    ).order_by('-created_at')
    
    context = {'pending_courses': pending_courses}
    return render(request, 'courses/admin_review_courses.html', context)

@login_required
@admin_required
def admin_approve_course(request, slug):
    """Admin approves course"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id,
        status='pending'
    )
    
    course.status = 'approved'
    course.reviewed_by = request.user
    course.reviewed_at = timezone.now()
    course.is_active = True
    course.save()
    
    messages.success(request, f'Course "{course.title}" approved successfully!')
    return redirect('admin_review_courses')

@login_required
@admin_required
def admin_reject_course(request, slug):
    """Admin rejects course"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id,
        status='pending'
    )
    
    if request.method == 'POST':
        reason = request.POST.get('reason', '')
        course.status = 'rejected'
        course.reviewed_by = request.user
        course.reviewed_at = timezone.now()
        course.rejection_reason = reason
        course.save()
        
        messages.success(request, f'Course "{course.title}" rejected.')
        return redirect('admin_review_courses')
    
    return render(request, 'courses/reject_course.html', {'course': course})

# Course Interactions
@login_required
def toggle_course_like(request, slug):
    """Toggle course like"""
    course = get_object_or_404(
        Course, 
        slug=slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    like, created = CourseLike.objects.get_or_create(
        user=request.user,
        course=course
    )
    
    if not created:
        like.delete()
        liked = False
    else:
        liked = True
    
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'liked': liked,
            'likes_count': course.likes_count
        })
    
    return redirect('course_detail', slug=slug)

# Task Submission
@login_required
def submit_task(request, course_slug, task_id):
    """Submit task"""
    if request.user.role != 'student':
        messages.error(request, 'Only students can submit tasks.')
        return redirect('task_detail', course_slug=course_slug, task_id=task_id)
    
    course = get_object_or_404(
        Course, 
        slug=course_slug, 
        trainer__user__organization_id=request.user.organization_id
    )
    
    task = get_object_or_404(Task, id=task_id, course=course)
    
    if not Enrollment.objects.filter(user=request.user, course=course, is_active=True).exists():
        messages.error(request, 'You must be enrolled in this course to submit tasks.')
        return redirect('course_detail', slug=course_slug)
    
    if request.method == 'POST':
        submission_text = request.POST.get('submission_text', '')
        file_upload = request.FILES.get('file_upload')
        
        submission, created = TaskSubmission.objects.update_or_create(
            user=request.user,
            task=task,
            defaults={
                'submission_text': submission_text,
                'file_upload': file_upload,
                'status': 'submitted'
            }
        )
        
        messages.success(request, 'Task submitted successfully!')
        return redirect('task_detail', course_slug=course_slug, task_id=task_id)
    
    return redirect('task_detail', course_slug=course_slug, task_id=task_id)

@login_required
def get_timer_status(request, course_slug, task_id):
    """Get timer status for timed tasks"""
    task = get_object_or_404(Task, id=task_id)
    
    return JsonResponse({
        'time_limit': task.time_limit or 0,
        'time_remaining': task.time_limit or 0
    })

# Trainer Dashboard Functions
@login_required
@trainer_required
def add_class_schedule(request):
    """Add class schedule"""
    if request.method == 'POST':
        course_id = request.POST.get('course')
        date = request.POST.get('date')
        time = request.POST.get('time')
        topic = request.POST.get('topic', '')
        
        if course_id and date and time:
            course = get_object_or_404(Course, id=course_id, trainer__user=request.user)
            
            ClassSchedule.objects.create(
                course=course,
                trainer=request.user.trainer_profile,
                date=date,
                time=time,
                topic=topic
            )
            
            messages.success(request, 'Class schedule added successfully!')
        else:
            messages.error(request, 'All fields are required.')
    
    return redirect('trainer_dashboard')

@login_required
@trainer_required
def mark_attendance(request):
    """Mark student attendance"""
    if request.method == 'POST':
        schedule_id = request.POST.get('schedule')
        student_ids = request.POST.getlist('students')
        
        schedule = get_object_or_404(ClassSchedule, id=schedule_id, trainer__user=request.user)
        
        for student_id in student_ids:
            student = get_object_or_404(User, id=student_id, role='student')
            StudentAttendance.objects.update_or_create(
                schedule=schedule,
                student=student,
                defaults={
                    'status': 'present',
                    'marked_by': request.user
                }
            )
        
        messages.success(request, 'Attendance marked successfully!')
    
    return redirect('trainer_dashboard')

@login_required
@trainer_required
def add_training_note(request):
    """Add training note"""
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        course_id = request.POST.get('course')
        
        if title and content:
            course = None
            if course_id:
                course = get_object_or_404(Course, id=course_id, trainer__user=request.user)
            
            TrainingNote.objects.create(
                trainer=request.user.trainer_profile,
                course=course,
                title=title,
                content=content
            )
            
            messages.success(request, 'Training note added successfully!')
        else:
            messages.error(request, 'Title and content are required.')
    
    return redirect('trainer_dashboard')

# Course Notes Management
@login_required
def edit_course_note(request, slug, note_id):
    """Edit course note"""
    course = get_object_or_404(Course, slug=slug, trainer__user=request.user)
    note = get_object_or_404(CourseNote, id=note_id, course=course)
    
    if request.method == 'POST':
        note.title = request.POST.get('title', note.title)
        note.description = request.POST.get('description', note.description)
        note.order = int(request.POST.get('order', note.order))
        note.is_active = request.POST.get('is_active') == 'on'
        
        if 'file' in request.FILES:
            note.file = request.FILES['file']
        
        note.save()
        messages.success(request, 'Course note updated successfully!')
        return redirect('course_notes', slug=slug)
    
    return render(request, 'edit_course_note.html', {'course': course, 'note': note})

@login_required
def delete_course_note(request, slug, note_id):
    """Delete course note"""
    course = get_object_or_404(Course, slug=slug, trainer__user=request.user)
    note = get_object_or_404(CourseNote, id=note_id, course=course)
    
    if request.method == 'POST':
        note.delete()
        messages.success(request, 'Course note deleted successfully!')
        return redirect('course_notes', slug=slug)
    
    return render(request, 'confirm_delete.html', {'object': note, 'type': 'note'})

# Profile Management
@login_required
def profile_edit(request):
    """Edit user profile"""
    if request.method == 'POST':
        request.user.first_name = request.POST.get('first_name', request.user.first_name)
        request.user.last_name = request.POST.get('last_name', request.user.last_name)
        request.user.phone = request.POST.get('phone', request.user.phone)
        request.user.location = request.POST.get('location', request.user.location)
        
        if 'avatar' in request.FILES:
            request.user.avatar = request.FILES['avatar']
        
        request.user.save()
        messages.success(request, 'Profile updated successfully!')
        return redirect('profile_view')
    
    return render(request, 'profile_edit.html')

# Admin Note Visibility Management
@login_required
@admin_required
def bulk_note_visibility(request, course_id=None):
    """Bulk manage note visibility"""
    if course_id:
        course = get_object_or_404(
            Course, 
            id=course_id, 
            trainer__user__organization_id=request.user.organization_id
        )
        notes = CourseNote.objects.filter(course=course)
    else:
        notes = CourseNote.objects.filter(
            course__trainer__user__organization_id=request.user.organization_id
        )
    
    if request.method == 'POST':
        note_ids = request.POST.getlist('notes')
        action = request.POST.get('action')
        
        if action == 'make_visible':
            notes.filter(id__in=note_ids).update(is_active=True)
            messages.success(request, 'Selected notes made visible.')
        elif action == 'make_hidden':
            notes.filter(id__in=note_ids).update(is_active=False)
            messages.success(request, 'Selected notes hidden.')
    
    context = {
        'notes': notes,
        'course': course if course_id else None
    }
    
    return render(request, 'admin/bulk_note_visibility.html', context)

@login_required
@admin_required
def ajax_note_visibility(request):
    """AJAX endpoint for note visibility"""
    if request.method == 'POST':
        note_id = request.POST.get('note_id')
        visible = request.POST.get('visible') == 'true'
        
        try:
            note = CourseNote.objects.get(
                id=note_id,
                course__trainer__user__organization_id=request.user.organization_id
            )
            note.is_active = visible
            note.save()
            
            return JsonResponse({'success': True})
        except CourseNote.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Note not found'})
    
    return JsonResponse({'success': False, 'error': 'Invalid request'})
# Profile View
@login_required
def profile_view(request):
    """User profile view"""
    return render(request, 'profile.html')