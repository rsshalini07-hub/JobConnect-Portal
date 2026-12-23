from django import forms
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone
from django.core.exceptions import ValidationError
import re

from .models import UserProfile


# COMMON VALIDATION FUNCTIONS

def normalize_phone(phone):
    phone = re.sub(r"[\s\-()]", "", phone or "")

    if phone.startswith("+91"):
        phone = phone[3:]

    if not re.fullmatch(r"[6-9]\d{9}", phone):
        raise ValidationError(
            "Enter a valid 10-digit Indian mobile number."
        )

    return phone


def is_phone_already_registered(phone, exclude_user=None):
    profiles = UserProfile.objects.exclude(
        phone__isnull=True
    ).exclude(phone="")

    if exclude_user:
        profiles = profiles.exclude(user=exclude_user)

    for profile in profiles:
        try:
            existing_phone = normalize_phone(profile.phone)

            if existing_phone == phone:
                return True

        except ValidationError:
            continue

    return False


# REGISTRATION FORM

class RegistrationForm(UserCreationForm):

    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter first name'
        })
    )

    last_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter last name'
        })
    )

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter email address'
        })
    )

    phone = forms.CharField(
        max_length=15,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter 10-digit mobile number'
        })
    )

    role = forms.ChoiceField(
        choices=[
            ('candidate', 'Candidate / Job Seeker'),
            ('recruiter', 'Recruiter / Company'),
        ],
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    class Meta:
        model = User
        fields = [
            'first_name',
            'last_name',
            'username',
            'email',
            'phone',
            'role',
            'password1',
            'password2',
        ]

    def clean_first_name(self):
        first_name = self.cleaned_data['first_name'].strip()

        if not first_name:
            raise ValidationError("First name is required.")

        return first_name

    def clean_last_name(self):
        last_name = self.cleaned_data['last_name'].strip()

        if not last_name:
            raise ValidationError("Last name is required.")

        return last_name

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "This email address is already registered."
            )

        return email

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data['phone'])

        if is_phone_already_registered(phone):
            raise ValidationError(
                "This phone number is already registered."
            )

        return phone

    def clean_username(self):
        username = self.cleaned_data['username'].strip()

        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError(
                "This username is already taken."
            )

        return username

    def save(self, commit=True):
        user = super().save(commit=False)

        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.email = self.cleaned_data['email']

        if commit:
            user.save()

            UserProfile.objects.create(
                user=user,
                role=self.cleaned_data['role'],
                phone=self.cleaned_data['phone']
            )

            if self.cleaned_data['role'] == 'recruiter':
                recruiter_group, created = Group.objects.get_or_create(
                    name='Recruiter'
                )

                user.groups.add(recruiter_group)

        return user


# USER PROFILE UPDATE FORM

class UserUpdateForm(forms.ModelForm):

    class Meta:
        model = User
        fields = [
            'first_name',
            'last_name',
            'email'
        ]

        widgets = {
            'first_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter first name'
            }),

            'last_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter last name'
            }),

            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter email address'
            }),
        }

    def clean_first_name(self):
        first_name = self.cleaned_data['first_name'].strip()

        if not first_name:
            raise ValidationError("First name is required.")

        return first_name

    def clean_last_name(self):
        last_name = self.cleaned_data['last_name'].strip()

        if not last_name:
            raise ValidationError("Last name is required.")

        return last_name

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()

        if User.objects.filter(
            email__iexact=email
        ).exclude(pk=self.instance.pk).exists():

            raise ValidationError(
                "This email address is already used by another account."
            )

        return email


# USER PROFILE DETAILS FORM

class UserProfileUpdateForm(forms.ModelForm):

    class Meta:
        model = UserProfile

        fields = [
            'phone',
            'birthday',
            'profile_image',
            'education',
            'skills',
        ]

        widgets = {
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter 10-digit mobile number'
            }),

            'birthday': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date'
            }),

            'profile_image': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*'
            }),

            'education': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Example: B.E Computer Science, Fatima Michael College, 2026',
                'rows': 3
            }),

            'skills': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Example: Python, Django, HTML, CSS, JavaScript, MySQL',
                'rows': 3
            }),
        }

    def clean_phone(self):
        phone = normalize_phone(self.cleaned_data['phone'])

        if is_phone_already_registered(
            phone,
            exclude_user=self.instance.user
        ):
            raise ValidationError(
                "This phone number is already used by another account."
            )

        return phone

    def clean_birthday(self):
        birthday = self.cleaned_data.get('birthday')

        if birthday and birthday > timezone.localdate():
            raise ValidationError(
                "Birthday cannot be a future date."
            )

        return birthday

    def clean_profile_image(self):
        image = self.cleaned_data.get('profile_image')

        if image:
            max_size = 5 * 1024 * 1024

            if image.size > max_size:
                raise ValidationError(
                    "Profile image size must not exceed 5 MB."
                )

        return image

    def clean_education(self):
        education = self.cleaned_data.get('education', '').strip()

        if len(education) > 2000:
            raise ValidationError(
                "Education details must not exceed 2000 characters."
            )

        return education

    def clean_skills(self):
        skills = self.cleaned_data.get('skills', '').strip()

        if len(skills) > 2000:
            raise ValidationError(
                "Skills must not exceed 2000 characters."
            )

        return skills