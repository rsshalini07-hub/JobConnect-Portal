from django.db import models
from django.contrib.auth.models import User


class CompanyVerification(models.Model):

    STATUS_CHOICES = [
        ("Pending", "Pending"),
        ("Approved", "Approved"),
        ("Rejected", "Rejected"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="company_verification"
    )

    company_name = models.CharField(max_length=200)
    registration_number = models.CharField(
        max_length=100,
        unique=True
    )
    company_email = models.EmailField()
    company_phone = models.CharField(max_length=15)
    website = models.URLField(blank=True)
    address = models.TextField()

    company_document = models.FileField(
        upload_to="company_verification/"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="Pending"
    )

    admin_remarks = models.TextField(blank=True)

    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_companies"
    )

    class Meta:
        ordering = ["-submitted_at"]
        verbose_name = "Company Verification"
        verbose_name_plural = "Company Verifications"

    def __str__(self):
        return f"{self.company_name} - {self.status}"