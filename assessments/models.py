
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

from jobs.models import Job, JobApplication


class Assessment(models.Model):

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)

    job = models.ForeignKey(
        Job,
        on_delete=models.CASCADE,
        related_name="assessments"
    )

    recruiter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="created_assessments"
    )

    duration_minutes = models.PositiveIntegerField(default=30)
    total_marks = models.PositiveIntegerField(default=0)

    is_active = models.BooleanField(default=True)

    start_at = models.DateTimeField(null=True, blank=True)
    end_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    @property
    def is_available(self):
        now = timezone.now()

        if not self.is_active:
            return False

        if self.start_at and now < self.start_at:
            return False

        if self.end_at and now > self.end_at:
            return False

        return True


class AssessmentQuestion(models.Model):

    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.CASCADE,
        related_name="questions"
    )

    question_text = models.TextField()

    marks = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=1)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.question_text[:80]


class AssessmentOption(models.Model):

    question = models.ForeignKey(
        AssessmentQuestion,
        on_delete=models.CASCADE,
        related_name="options"
    )

    option_text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.option_text


class AssessmentAttempt(models.Model):

    STATUS_CHOICES = [
        ("In Progress", "In Progress"),
        ("Submitted", "Submitted"),
        ("Expired", "Expired"),
    ]

    assessment = models.ForeignKey(
        Assessment,
        on_delete=models.CASCADE,
        related_name="attempts"
    )

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="assessment_attempts"
    )

    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    score = models.PositiveIntegerField(default=0)
    total_marks = models.PositiveIntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="In Progress"
    )

    class Meta:
        ordering = ["-started_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["assessment", "application"],
                name="unique_assessment_application_attempt"
            )
        ]

    def __str__(self):
        return (
            f"{self.application.candidate.username} - "
            f"{self.assessment.title}"
        )


class AssessmentAnswer(models.Model):

    attempt = models.ForeignKey(
        AssessmentAttempt,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    question = models.ForeignKey(
        AssessmentQuestion,
        on_delete=models.CASCADE,
        related_name="answers"
    )

    selected_option = models.ForeignKey(
        AssessmentOption,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="selected_answers"
    )

    is_correct = models.BooleanField(default=False)
    marks_awarded = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["attempt", "question"],
                name="unique_attempt_question_answer"
            )
        ]

    def __str__(self):
        return f"Answer - {self.question.id}"
