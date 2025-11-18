# Content Management Forms
from django import forms
from .models import OrganizationContent

class OrganizationContentForm(forms.ModelForm):
    """Form for customizing organization content"""
    
    class Meta:
        model = OrganizationContent
        fields = [
            'hero_title', 'hero_subtitle', 'hero_image',
            'about_title', 'about_description', 'about_image',
            'contact_address', 'contact_phone', 'contact_email', 'contact_map_embed',
            'whatsapp_number', 'whatsapp_message'
        ]
        
        widgets = {
            'hero_title': forms.TextInput(attrs={'class': 'form-control'}),
            'hero_subtitle': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'hero_image': forms.FileInput(attrs={'class': 'form-control'}),
            
            'about_title': forms.TextInput(attrs={'class': 'form-control'}),
            'about_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'about_image': forms.FileInput(attrs={'class': 'form-control'}),
            
            'contact_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'contact_phone': forms.TextInput(attrs={'class': 'form-control'}),
            'contact_email': forms.EmailInput(attrs={'class': 'form-control'}),
            'contact_map_embed': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            
            'whatsapp_number': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+1234567890'}),
            'whatsapp_message': forms.TextInput(attrs={'class': 'form-control'}),
        }
        
        help_texts = {
            'hero_image': 'Upload a high-quality image for the homepage hero section',
            'about_image': 'Upload an image that represents your organization',
            'contact_map_embed': 'Paste Google Maps embed code here',
            'whatsapp_number': 'Include country code (e.g., +1234567890)',
            'whatsapp_message': 'Default message when users click WhatsApp button',
        }