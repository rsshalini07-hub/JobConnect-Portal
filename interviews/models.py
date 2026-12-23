from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from jobs.models import JobApplication


class Interview(models.Model):

    ROUND_CHOICES = [
        ("HR", "HR Interview"),
        ("Technical", "Technical Interview"),
        ("Coding", "Coding Assessment"),
        ("Managerial", "Managerial Interview"),
        ("Final", "Final Interview"),
    ]

    MODE_CHOICES = [
        ("Online", "Online"),
        ("Offline", "Offline"),
    ]

    STATUS_CHOICES = [
        ("Scheduled", "Scheduled"),
        ("Rescheduled", "Rescheduled"),
        ("Completed", "Completed"),
        ("Cancelled", "Cancelled"),
        ("No Show", "No Show"),
    ]

    RESULT_CHOICES = [
        ("Pending", "Pending"),
        ("Selected", "Selected"),
        ("Rejected", "Rejected"),
        ("Next Round", "Next Round"),
        ("On Hold", "On Hold"),
    ]

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="interviews"
    )

    recruiter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="scheduled_interviews"
    )

    interview_round = models.CharField(
        max_length=30,
        choices=ROUND_CHOICES
    )

    scheduled_at = models.DateTimeField()
    reminder_sent_for = models.DateTimeField(
    null=True,
    blank=True
)
    mode = models.CharField(
        max_length=20,
        choices=MODE_CHOICES,
        default="Online"
    )

    meeting_link = models.URLField(blank=True)
    location = models.CharField(max_length=250, blank=True)
    interviewer_name = models.CharField(max_length=150, blank=True)
    instructions = models.TextField(blank=True)
    notes = models.TextField(blank=True)

    status = models.CharField(
        max_length=30,
        choices=STATUS_CHOICES,
        default="Scheduled"
    )

    result = models.CharField(
        max_length=30,
        choices=RESULT_CHOICES,
        default="Pending"
    )

    technical_rating = models.PositiveSmallIntegerField(
        null=True, blank=True
    )

    communication_rating = models.PositiveSmallIntegerField(
        null=True, blank=True
    )

    problem_solving_rating = models.PositiveSmallIntegerField(
        null=True, blank=True
    )

    overall_rating = models.PositiveSmallIntegerField(
        null=True, blank=True
    )

    feedback = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["scheduled_at"]

    def __str__(self):
        return (
            f"{self.application.candidate.username} - "
            f"{self.application.job.title} - "
            f"{self.interview_round}"
        )

    @property
    def is_upcoming(self):
        return (
            self.scheduled_at > timezone.now()
            and self.status in ["Scheduled", "Rescheduled"]
        )


class InterviewRescheduleRequest(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    interview = models.ForeignKey(
        Interview,
        on_delete=models.CASCADE,
        related_name="reschedule_requests"
    )

    candidate = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="interview_reschedule_requests"
    )

    requested_at = models.DateTimeField()
    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    recruiter_response = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.candidate.username} - "
            f"{self.interview.interview_round} - "
            f"{self.status}"
        )