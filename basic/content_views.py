# Content Management Views
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages

@login_required
def customize_content(request):
    """Customize organization content - placeholder"""
    if request.user.role != 'admin' or not request.user.organization_id:
        messages.error(request, 'Only organization admins can customize content.')
        return redirect('home')
    
    return render(request, 'content/customize.html')