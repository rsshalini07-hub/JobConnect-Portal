from django import forms
from .models import Job, JobApplication


class JobForm(forms.ModelForm):

    class Meta:
        model = Job

        fields = [
            "title",
            "company_name",
            "category",
            "location",
            "job_type",
            "experience",
            "salary",
            "description",
            "requirements",
            "skills_required",
            "is_active",
        ]

        widgets = {
            "title": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter job title",
            }),

            "company_name": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter company name",
            }),

            "category": forms.Select(attrs={
                "class": "form-control",
            }),

            "location": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Enter job location",
            }),

            "job_type": forms.Select(attrs={
                "class": "form-control",
            }),

            "experience": forms.Select(attrs={
                "class": "form-control",
            }),

            "salary": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Example: ₹15,000 - ₹25,000",
            }),

            "description": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Describe the job role",
            }),

            "requirements": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Enter job requirements",
            }),

            "skills_required": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Python, Django, HTML, CSS",
            }),

            "is_active": forms.CheckboxInput(attrs={
                "class": "form-check-input",
            }),
        }


class JobApplicationForm(forms.ModelForm):

    class Meta:
        model = JobApplication
        fields = ["cover_letter"]

        widgets = {
            "cover_letter": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 5,
                "placeholder": "Write a short cover letter",
            }),
        }