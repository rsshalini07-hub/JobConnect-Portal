from django.db import models
from django.contrib.auth.models import User


class ActivityLog(models.Model):

    ACTION_CHOICES = [
        ("USER_REGISTERED", "User Registered"),
        ("LOGIN", "User Login"),
        ("LOGOUT", "User Logout"),
        ("JOB_CREATED", "Job Created"),
        ("JOB_STATUS_CHANGED", "Job Status Changed"),
        ("APPLICATION_CREATED", "Application Submitted"),
        ("APPLICATION_STATUS_CHANGED", "Application Status Changed"),
        ("INTERVIEW_CREATED", "Interview Scheduled"),
        ("INTERVIEW_UPDATED", "Interview Updated"),
        ("USER_STATUS_CHANGED", "User Account Status Changed"),
    ]

    actor = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="activity_logs"
    )

    action = models.CharField(
        max_length=40,
        choices=ACTION_CHOICES
    )

    description = models.TextField()

    target_type = models.CharField(
        max_length=100,
        blank=True
    )

    target_id = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Activity Log"
        verbose_name_plural = "Activity Logs"

    def __str__(self):
        username = self.actor.username if self.actor else "Unknown User"
        return f"{username} - {self.get_action_display()}"