from django.db import models
from django.contrib.auth.models import User


class UserProfile(models.Model):

    ROLE_CHOICES = [
        ('candidate', 'Candidate'),
        ('recruiter', 'Recruiter'),
        ('admin', 'Admin'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profile'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='candidate'
    )

    phone = models.CharField(max_length=15, blank=True)

    birthday = models.DateField(null=True, blank=True)

    profile_image = models.ImageField(
        upload_to='profile_images/',
        null=True,
        blank=True
    )

    # Candidate professional details
    education = models.TextField(
        blank=True,
        help_text="Enter your degree, college and graduation year."
    )

    skills = models.TextField(
        blank=True,
        help_text="Enter your skills separated by commas."
    )

    email_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    def get_profile_completion(self):
        """
        Calculate profile completion based on available information.
        """

        fields = [
            bool(self.user.first_name.strip()),
            bool(self.user.last_name.strip()),
            bool(self.user.email.strip()),
            bool(self.phone.strip()),
            bool(self.birthday),
            bool(self.profile_image),
            bool(self.education.strip()),
            bool(self.skills.strip()),
        ]

        completed = sum(fields)
        total = len(fields)

        return round((completed / total) * 100)

    def __str__(self):
        return f"{self.user.username} - {self.role}"