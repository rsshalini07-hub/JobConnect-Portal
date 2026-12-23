from django.db import models
from django.contrib.auth.models import User
from jobs.models import JobApplication


class Offer(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Accepted", "Accepted"),
        ("Rejected", "Rejected"),
        ("Withdrawn", "Withdrawn"),
        ("Expired", "Expired"),
    ]

    application = models.OneToOneField(
        JobApplication,
        on_delete=models.CASCADE,
        related_name="job_offer"
    )

    recruiter = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_job_offers"
    )

    offered_salary = models.DecimalField(
        max_digits=12,
        decimal_places=2
    )

    joining_date = models.DateField()

    expiry_date = models.DateField()

    offer_message = models.TextField(blank=True)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    responded_at = models.DateTimeField(
        null=True,
        blank=True
    )

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Offer - {self.application.candidate.username} - {self.status}"