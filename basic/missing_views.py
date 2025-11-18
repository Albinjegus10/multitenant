# Missing View Functions - Add these to views.py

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
    
    from .models import CourseLike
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