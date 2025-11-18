# Multi-Tenant Django Application - Forms
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, Organization, Course

class UserRegistrationForm(UserCreationForm):
    """User registration form - Public registration is only for Organization Administrators"""
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter your email'})
    )
    first_name = forms.CharField(
        max_length=30, 
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your first name'})
    )
    last_name = forms.CharField(
        max_length=30, 
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your last name'})
    )
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your phone number'})
    )
    # Hidden field - always admin for public registration
    role = forms.CharField(
        initial='admin',
        widget=forms.HiddenInput(),
        required=False
    )
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'phone', 'role', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Choose a username'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Enter password'})
        self.fields['password2'].widget.attrs.update({'class': 'form-control', 'placeholder': 'Confirm password'})
    
    def clean_role(self):
        # Always return 'admin' for public registration
        return 'admin'
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.phone = self.cleaned_data.get('phone', '')
        # Public registration always creates admin users
        user.role = 'admin'
        
        if commit:
            user.save()
        return user

class OrganizationSetupForm(forms.ModelForm):
    """Organization setup form for admin users"""
    
    class Meta:
        model = Organization
        fields = ['name', 'contact_email', 'contact_phone', 'address', 'logo']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].help_text = 'Enter your organization name'
        self.fields['contact_email'].help_text = 'Primary contact email for your organization'
        self.fields['logo'].help_text = 'Upload your organization logo (optional)'

class CourseForm(forms.ModelForm):
    """Course creation/editing form"""
    
    class Meta:
        model = Course
        fields = [
            'title', 'description', 'short_description', 'price', 'discount_price',
            'image', 'difficulty_level', 'duration_weeks', 'start_date', 'end_date',
            'schedule_days', 'schedule_start', 'schedule_end', 'available_seats'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'short_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'discount_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'difficulty_level': forms.Select(attrs={'class': 'form-control'}),
            'duration_weeks': forms.NumberInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'schedule_days': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Mon, Wed, Fri'}),
            'schedule_start': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'schedule_end': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'available_seats': forms.NumberInput(attrs={'class': 'form-control'}),
        }

class ContactForm(forms.Form):
    """Contact form"""
    name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    subject = forms.CharField(
        max_length=200,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5})
    )