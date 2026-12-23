from django.test import TestCase
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from jobs.models import Job, JobApplication
from .models import Offer


class OfferModelTest(TestCase):

    def setUp(self):

        self.recruiter = User.objects.create_user(
            username="test_recruiter",
            password="testpassword123",
        )

        self.candidate = User.objects.create_user(
            username="test_candidate",
            password="testpassword123",
        )

        self.job = Job.objects.create(
            title="Python Developer",
            company_name="Test Company",
            location="Madurai",
            job_type="Full Time",
            experience="Fresher",
            description="Python Developer job",
            requirements="Python and Django",
            recruiter=self.recruiter,
        )

        self.application = JobApplication.objects.create(
            candidate=self.candidate,
            job=self.job,
            cover_letter="I am interested in this job.",
        )

    def test_offer_creation(self):

        offer = Offer.objects.create(
            application=self.application,
            recruiter=self.recruiter,
            offered_salary=Decimal("25000.00"),
            joining_date=timezone.localdate() + timedelta(days=30),
            expiry_date=timezone.localdate() + timedelta(days=10),
        )

        self.assertEqual(offer.status, "Pending")
        self.assertEqual(offer.offered_salary, Decimal("25000.00"))