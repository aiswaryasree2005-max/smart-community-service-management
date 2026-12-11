from django import forms
from .models import ServiceRequest, ServiceCategory, RequestStatusHistory, PriorityHistory, RequestFeedback
from accounts.models import User

class ServiceRequestForm(forms.ModelForm):
    PRIORITY_EXPLANATIONS = {
        'LOW': 'Minor issue that does not require immediate attention.',
        'MEDIUM': 'Normal maintenance issue that should be handled within a reasonable time.',
        'HIGH': 'Important issue that requires faster attention.',
        'URGENT': 'Critical issue requiring immediate attention.',
    }

    class Meta:
        model = ServiceRequest
        fields = ['category', 'title', 'description', 'reported_priority', 'image']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-select', 'required': 'required'}),
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Major water pipe leakage under bathroom sink', 'required': 'required'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Provide detailed information about the issue, location inside premises, etc.', 'required': 'required'}),
            'reported_priority': forms.RadioSelect(attrs={'class': 'form-check-input', 'required': 'required'}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': 'image/*'}),
        }
        labels = {
            'category': 'Service Category',
            'title': 'Complaint Title',
            'description': 'Detailed Description',
            'reported_priority': 'Complaint Priority',
            'image': 'Supporting Image (Optional)',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only active categories
        self.fields['category'].queryset = ServiceCategory.objects.filter(active=True)
        self.fields['reported_priority'].initial = 'MEDIUM'

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if image:
            # Validate max size: 5MB
            if image.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Uploaded image size must not exceed 5MB.")
            # Validate content type
            content_type = getattr(image, 'content_type', '')
            if content_type and not content_type.startswith('image/'):
                raise forms.ValidationError("Invalid file type. Please upload a valid JPEG, PNG, or WebP image.")
        return image


class AdminReviewForm(forms.ModelForm):
    priority_change_reason = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Provide reason if changing resident priority...'}),
        required=False,
        label="Priority Change Reason (Required if priority modified)"
    )

    class Meta:
        model = ServiceRequest
        fields = ['admin_priority', 'status', 'assigned_staff', 'admin_remarks']
        widgets = {
            'admin_priority': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'assigned_staff': forms.Select(attrs={'class': 'form-select'}),
            'admin_remarks': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Administrative notes or instructions for staff...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['assigned_staff'].queryset = User.objects.filter(role=User.ROLE_STAFF, is_active=True)
        self.fields['assigned_staff'].required = False


class StaffUpdateForm(forms.ModelForm):
    class Meta:
        model = ServiceRequest
        fields = ['status', 'staff_remarks']
        widgets = {
            'status': forms.Select(
                choices=[
                    ('IN_PROGRESS', 'In Progress - Work Started'),
                    ('COMPLETED', 'Completed - Work Finished'),
                ],
                attrs={'class': 'form-select'}
            ),
            'staff_remarks': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe work completed, materials used, or progress updates...', 'required': 'required'}
            ),
        }
        labels = {
            'status': 'Work Status',
            'staff_remarks': 'Maintenance Remarks',
        }


class ServiceCategoryForm(forms.ModelForm):
    class Meta:
        model = ServiceCategory
        fields = ['category_name', 'description', 'active']
        widgets = {
            'category_name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Category Name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Brief description of issues handled under this category'}),
            'active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class FeedbackForm(forms.ModelForm):
    class Meta:
        model = RequestFeedback
        fields = ['rating', 'comments']
        widgets = {
            'rating': forms.RadioSelect(
                choices=RequestFeedback.RATING_CHOICES,
                attrs={'class': 'form-check-input', 'required': 'required'}
            ),
            'comments': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Share your experience with the service, timeliness, staff behavior, etc. (Optional)'
                }
            ),
        }
        labels = {
            'rating': 'Service Rating',
            'comments': 'Comments',
        }

    def clean_rating(self):
        rating = self.cleaned_data.get('rating')
        if not rating or rating < 1 or rating > 5:
            raise forms.ValidationError("Please select a rating between 1 and 5 stars.")
        return rating
